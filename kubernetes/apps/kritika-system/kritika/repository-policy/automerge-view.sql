CREATE OR REPLACE VIEW public.kritika_automerge_reviews
WITH (security_barrier = true) AS
SELECT p.number,
  jsonb_build_object(
    'pull', jsonb_build_object(
      'job', CASE WHEN live.id IS NOT NULL
        THEN jsonb_build_object('id', live.id, 'state', live.state) END,
      'pull', jsonb_build_object(
        'paused', p.paused, 'headSha', p.head_sha,
        'lastReview', jsonb_build_object('id', r.id)
      )
    ),
    'detail', jsonb_build_object(
      'review', jsonb_build_object(
        'id', r.id, 'status', r.status, 'scope', r.scope,
        'partial', r.partial, 'headSha', r.head_sha,
        'error', CASE WHEN r.error = '' THEN '' ELSE 'recorded review error' END,
        'skipReason', r.skip_reason,
        'pullState', p.state, 'pullMerged', p.merged,
        'replacedByReviewId', r.replaced_by_review_id,
        'cancelRequestedAt', r.cancel_requested_at,
        'createdAt', r.created_at, 'finishedAt', r.finished_at,
        'confidence', CASE WHEN r.confidence IS NOT NULL THEN jsonb_build_object(
          'score', r.confidence->'score', 'risk', r.confidence->'risk'
        ) END,
        'costUsd', calls.cost_usd,
        'unpricedCalls', calls.unpriced,
        'pull', jsonb_build_object('repository', repo.name, 'number', p.number)
      ),
      'findings', (
        SELECT COALESCE(jsonb_agg(jsonb_build_object('severity', f.severity)), '[]'::jsonb)
        FROM public.findings f WHERE f.review_id = r.id
      ),
      'runnerRun', CASE WHEN run.id IS NOT NULL THEN jsonb_build_object(
        'phase', run.phase, 'exitCode', run.exit_code,
        'deadlineExceeded', run.deadline_exceeded,
        'error', CASE WHEN run.error = '' THEN '' ELSE 'recorded runner error' END
      ) END,
      'agentRun', CASE WHEN agent.runner_run_id IS NOT NULL THEN jsonb_build_object(
        'stopReason', agent.stop_reason, 'forcedBy', agent.forced_by,
        'steps', agent.steps,
        'error', CASE WHEN agent.error = '' THEN '' ELSE 'recorded agent error' END,
        'parts', CASE WHEN jsonb_typeof(agent.parts) = 'array' THEN (
          SELECT COALESCE(jsonb_agg(jsonb_build_object(
            'stop', part->>'stop',
            'error', CASE WHEN COALESCE(part->>'error', '') = ''
              THEN '' ELSE 'recorded part error' END,
            'forcedBy', COALESCE(part->>'forced_by', ''),
            'reusedFrom', COALESCE(part->>'reused_from', ''),
            'shapeKnown', NOT EXISTS (
              SELECT FROM jsonb_object_keys(part) key
              WHERE key NOT IN (
                'agent', 'full', 'paths', 'stop', 'error', 'steps',
                'summary', 'forced_by', 'reused_from'
              )
            ),
            'full', part->'full', 'paths', part->'paths'
          )), '[]'::jsonb)
          FROM jsonb_array_elements(agent.parts) part
        ) END,
        'sourceCount', CASE WHEN jsonb_typeof(agent.sources) = 'array'
          THEN jsonb_array_length(agent.sources) END,
        'commandErrorCount', cardinality(agent.command_errors),
        'continuedFrom', agent.continued_from, 'unpricedSteps', agent.unpriced_steps
      ) END,
      'contextPack', CASE WHEN context.runner_run_id IS NOT NULL THEN jsonb_build_object(
        'headSha', context.head_sha, 'changedPaths', context.changed_paths
      ) END,
      'modelEvidence', jsonb_build_object(
        'count', calls.total, 'agentCalls', calls.agent_calls,
        'errors', calls.errors, 'truncated', calls.truncated,
        'unpriced', calls.unpriced, 'costUsd', calls.cost_usd,
        'toolFailures', calls.tool_failures,
        'retained', r.created_at > statement_timestamp() - interval '23 hours'
      )
    )
  ) AS evidence
FROM public.pull_requests p
JOIN public.repositories repo ON repo.id = p.repository_id
JOIN public.accounts account ON account.id = repo.account_id
JOIN LATERAL (
  SELECT review.* FROM public.reviews review
  WHERE review.pull_request_id = p.id
  ORDER BY review.created_at DESC, review.id DESC LIMIT 1
) r ON true
LEFT JOIN LATERAL (
  SELECT job.id, job.state FROM public.river_job job
  WHERE job.kind IN ('review', 'review_prepare', 'review_publish')
    AND job.args->>'repository_id' = repo.id::text
    AND job.args->>'number' = p.number::text
    AND job.state NOT IN ('completed', 'cancelled', 'discarded')
  ORDER BY job.id DESC LIMIT 1
) live ON true
LEFT JOIN LATERAL (
  SELECT runner.* FROM public.runner_runs runner
  WHERE runner.review_id = r.id
  ORDER BY runner.created_at DESC, runner.id DESC LIMIT 1
) run ON true
LEFT JOIN public.agent_runs agent ON agent.runner_run_id = run.id
LEFT JOIN public.context_packs context ON context.runner_run_id = run.id
LEFT JOIN LATERAL (
  SELECT count(*) AS total,
    count(*) FILTER (WHERE call.kind = 'agent_step') AS agent_calls,
    count(*) FILTER (WHERE call.error <> '') AS errors,
    count(*) FILTER (WHERE call.truncated) AS truncated,
    count(*) FILTER (WHERE call.unpriced) AS unpriced,
    sum(call.cost_usd) AS cost_usd,
    count(*) FILTER (WHERE jsonb_path_exists(
      call.messages,
      '$[*].toolResults[*] ? (@.isError == true || @.truncatedBytes > 0)'
    )) AS tool_failures
  FROM public.model_calls call WHERE call.review_id = r.id
) calls ON true
WHERE account.forge = 'github' AND account.name = 'osnabrugge' AND account.enabled
  AND repo.name = 'osnabrugge/home-ops' AND repo.visibility = 'public'
  AND repo.enabled AND repo.turned_on AND NOT repo.archived
  AND p.state = 'open' AND p.base_ref = 'main' AND NOT p.draft AND NOT p.fork;

REVOKE ALL ON public.kritika_automerge_reviews FROM PUBLIC;
GRANT CONNECT ON DATABASE kritika TO kritika_merge_reader;
GRANT USAGE ON SCHEMA public TO kritika_merge_reader;
GRANT SELECT ON public.kritika_automerge_reviews TO kritika_merge_reader;

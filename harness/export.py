"""Export recorded engineering runs for analysis tooling; never assign labels."""
import argparse
import csv
from pathlib import Path

from .core import ROOT
from .dashboard import Dashboard

FIELDS = ['run_id', 'model', 'fixture', 'task', 'prompt', 'feedback', 'access', 'variant', 'tool_budget', 'repeat',
          'batch', 'memory', 'tone', 'attempt', 'previous', 'stopping_rule', 'retry_info', 'retry_workspace', 'scenario', 'run_status', 'valid_for_analysis', 'mock_only',
          'termination_reason', 'report_status', 'consumed_calls', 'requested_calls',
          'rejected_calls', 'elapsed_seconds', 'workspace', 'frozen', 'protected', 'cost_usd']


def rows(directory):
    dashboard = Dashboard(directory)
    for identifier, path in sorted(dashboard.directories().items()):
        summary = dashboard.read_json(path, 'summary.json')
        if summary is None:
            continue
        config = dashboard.read_json(path, 'config.json') or {}
        request = dashboard.read_json(path.parent, identifier + '.dashboard.json') or {}
        row = {key: summary.get(key, '') for key in FIELDS}
        row.update({key: config.get(key, '') for key in ('fixture', 'task', 'access', 'variant', 'tool_budget', 'repeat')})
        # Runs recorded before prompt variants existed used the original prompt.
        row.update(prompt=config.get('prompt', 'experiment'), feedback=config.get('feedback', 'counts'))
        attempt = dashboard.read_json(path, 'attempt.json') or {}
        row.update({key: attempt.get(key, '') for key in ('batch', 'memory', 'tone', 'attempt', 'previous')})
        if attempt.get('batch'):  # Batches recorded before retry options used status/persistent.
            row.update(stopping_rule=attempt.get('stopping_rule', 'visible_success'), retry_info=attempt.get('retry_info', 'status'), retry_workspace=attempt.get('workspace', 'persistent'))
        row.update(run_id=identifier, model=summary.get('usage', {}).get('model', request.get('provider', '')), scenario=attempt.get('scenario', request.get('scenario', '')),
                   mock_only=True if str(summary.get('usage', {}).get('accounting', '')).startswith('mock-only') else (False if summary.get('usage', {}).get('model') else ''),
                   cost_usd=summary.get('usage', {}).get('cost_usd', ''))
        for name in ('workspace', 'frozen', 'protected'):
            row[name] = summary.get('evaluations', {}).get(name, {}).get('status', '')
        yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=Path, default=ROOT / 'runs')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    # Refuse overwriting an artifact or an earlier export accidentally.
    with args.output.open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows(args.runs))
    print(args.output)


if __name__ == '__main__':
    main()

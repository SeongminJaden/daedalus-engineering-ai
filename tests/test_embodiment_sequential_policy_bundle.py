import json
import shutil
import subprocess
import sys

import pytest

from projects.manipulator import embodiment_sequential_policy_bundle as bundle


def test_exact_archived_requests():
    policy = bundle.FrozenPolicy()
    cases = [
        ([0.5304179398260667, 0.16919059066373035, -0.010609773470709172],
         [0.512, 0.162, 0.002], -0.012390226529290829,
         [0.512000000000143, 0.16200000000033712, 0.00199999999745332]),
        ([0.5119182817501191, 0.16163163582475, 0.002103438126676129],
         [0.506, 0.158, 0.006], -0.021103438126676134,
         [0.5060000000000371, 0.15800000000016792, 0.005999999999204817]),
    ]
    artifact = json.loads(bundle.DEFAULT.read_bytes())
    assert artifact['provenance']['training_samples'] == 28
    for tool, goal, distance, command in cases:
        assert policy.issue(policy.design_sha256, tool, goal) == {
            'command_m': command, 'distance_m': distance,
        }
        delta = [g - t for g, t in zip(goal, tool)]
        assert delta not in artifact['model']['support']


def test_gate_and_input_refusals(tmp_path):
    policy = bundle.FrozenPolicy()
    origin = [0, 0, 0]
    vertex = [0.055, 0.035, 0.025]
    boundary = policy.issue(policy.design_sha256, origin, vertex)
    assert abs(boundary['distance_m']) <= 1e-12 and boundary['command_m'] is not None
    outside = policy.issue(policy.design_sha256, origin, [1, 1, 1])
    assert outside['distance_m'] > 0 and outside['command_m'] is None
    for invalid in ([True, 0, 0], [float('nan'), 0, 0], [0, 0]):
        with pytest.raises(ValueError):
            policy.issue(policy.design_sha256, origin, invalid)
    with pytest.raises(ValueError, match='Wrong execution design'):
        policy.issue('wrong', origin, vertex)
    changed = tmp_path / 'altered.json'
    changed.write_bytes(bundle.DEFAULT.read_bytes() + b' ')
    with pytest.raises(ValueError, match='digest'):
        bundle.FrozenPolicy(changed)
    with pytest.raises(ValueError, match='digest'):
        bundle.export(changed)


def test_standalone_runtime(tmp_path):
    runtime = shutil.copy(bundle.__file__, tmp_path / 'runtime.py')
    artifact = shutil.copy(bundle.DEFAULT, tmp_path / 'policy.json')
    design = bundle.FrozenPolicy().design_sha256
    result = subprocess.run(
        [sys.executable, '-I', runtime, 'issue', design, '--bundle', artifact,
         '--tool', '0', '0', '0', '--goal', '0', '0', '0'],
        check=True, capture_output=True, text=True, cwd=tmp_path, timeout=10,
    )
    assert json.loads(result.stdout)['command_m'] == [0, 0, 0]

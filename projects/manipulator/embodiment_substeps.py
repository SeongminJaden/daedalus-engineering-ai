"""Hold clipped joint torque constant across independently integrated plant substeps."""
import json

from .embodiment_path_replay import COM, PATH_SHA256, qualified_designs, replay


def study():
    cases = []
    for role, choice, arm, design in qualified_designs():
        runs = [replay(arm, design, 8, limit, plant_substeps=n)
                for limit in (10., 2.) for n in (1, 2, 4)]
        cases.append(dict(role=role, design_sha256=choice["design_sha256"], runs=runs))
    return dict(schema="daedalus.path_substeps.v1", path_sha256=PATH_SHA256, path_id="forward_to_offset",
                duration_s=2., planned_control_updates=96, controller_period_s=2/96, payload_kg=.5,
                payload_center_tool_m=COM, density_kg_m3=2700., kp_s_inv2=36., kd_s_inv=12.,
                model="Matched rigid plant and controller. Applied torque held constant until next update. "
                      "Inertia and bias evaluated at each plant substep. No friction or contact.",
                metrics="Sampled at controller boundaries plus first detected joint travel violation, including initial error.",
                cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))

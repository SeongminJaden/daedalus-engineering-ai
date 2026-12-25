# Joint motion implied by the local bayonet touch

The achieved-state contact experiment fixed the normal Jacobian, inertia and gravity throughout its 300 ms simulation. This diagnostic uses the archived scalar displacement and actuator commands to examine one plausible small-motion reconstruction. It neither integrates joint dynamics nor introduces another execution.

At the achieved pose let J be the normal Jacobian row and M the rigid-body mass matrix including the TCP point payload and shoulder rotor. The normal displacement direction is b = M⁻¹Jᵀ/(JM⁻¹Jᵀ). The carried velocity orthogonal to the normal in task space is w = q̇₀ − bJq̇₀. For each archived normal position x(t), set q(t) = q₀ + b[x(t)−x(0)] + wt. This preserves the initial joint pose and full velocity. Constant w and b are explicit assumptions; the scalar record cannot identify the true six-joint motion.

At each of 301 samples per request the evaluator recomputes FK, normal depth and spring force. At each of the 300 commanded samples it recomputes gravity and the normal Jacobian at the reconstructed pose, then maps the original signed thrust to joint torque. The terminal sample carries no command. The force screens use the original final 51 control samples and the registered peak-force limit.

The nominal touch remained within the 3.50 N·m inclusive cap with zero reserve. Its largest joint excursion was 0.004589 rad and maximum FK depth discrepancy was 0.458 µm. The overload exceeded the cap at 37 of 300 commands, peaking at 3.500092974 N·m at 43 ms. Its largest joint excursion was 0.005465 rad and depth discrepancy was 0.646 µm. The recomputed spring forces meet the nominal raw target and the overload's reduced target; the overload still misses the 2 N request. The small overload exceedance depends on the assumed reconstruction and static torque mapping. It motivates checking the governor in coupled dynamics. AK80 retains its blocked prefix.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_contact_joint_drift`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_contact_joint_drift.py`.

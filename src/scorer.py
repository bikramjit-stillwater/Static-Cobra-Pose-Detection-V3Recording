"""
Cobra Pose (Bhujangasana) validator - 6 steps.

  1. Pelvis on Floor (10%)
  2. Chest Lifted (20%)
  3. Backbend Angle (25%)
  4. Arms & Elbows (15%)
  5. Head & Neck (15%)
  6. Legs Extended (15%)

Side-view floor pose. Visibility: any ONE side fully visible suffices.
"""

import math


def calculate_angle(a, b, c):
    """Angle at vertex b formed by a-b-c, in degrees (0-180)."""
    ba = (a[0] - b[0], a[1] - b[1])
    bc = (c[0] - b[0], c[1] - b[1])
    dot = ba[0] * bc[0] + ba[1] * bc[1]
    mag_ba = math.sqrt(ba[0] ** 2 + ba[1] ** 2)
    mag_bc = math.sqrt(bc[0] ** 2 + bc[1] ** 2)
    if mag_ba == 0 or mag_bc == 0:
        return 0
    cos_angle = max(-1, min(1, dot / (mag_ba * mag_bc)))
    return math.degrees(math.acos(cos_angle))


def score_value(deviation, ideal_max, fail_min, curve="quadratic"):
    if deviation <= ideal_max:
        return 100.0
    if deviation >= fail_min:
        return 0.0
    span = fail_min - ideal_max
    over = deviation - ideal_max
    progress = over / span
    if curve == "quadratic":
        return round(100.0 * (1.0 - progress) ** 2, 1)
    return round(100.0 * (1.0 - progress), 1)


def _not_visible(step_num, name, body_part, cue):
    return {
        "step": step_num, "name": name,
        "passed": False, "score": 0.0,
        "issue": f"Cannot evaluate - {body_part} not visible in the frame",
        "cue": cue,
        "not_visible": True,
    }


def check_pelvis_on_floor(features, visible=True):
    if not visible:
        return _not_visible(1, "Pelvis on Floor", "hips/knees",
                            "Press your pelvis gently into the mat")
    pelvis_height = features["pelvis_height"]
    score = score_value(pelvis_height, 0.15, 0.45, "quadratic")
    passed = pelvis_height <= 0.25
    return {
        "step": 1, "name": "Pelvis on Floor",
        "passed": passed, "score": score,
        "issue": None if passed else
                 "Pelvis is lifted off the floor - keep your hips grounded",
        "cue": "Press your pelvis, thighs, and tops of feet gently into the mat",
        "not_visible": False,
    }


def check_chest_lifted(features, visible=True):
    if not visible:
        return _not_visible(2, "Chest Lifted", "shoulders and hips",
                            "Lift your chest off the floor as you inhale")
    chest_lift = features["chest_lift"]
    if chest_lift < 0:
        score = 0.0
    elif chest_lift < 0.5:
        score = round(100.0 * (chest_lift / 0.5) ** 2, 1)
    elif chest_lift <= 1.2:
        score = 100.0
    elif chest_lift <= 1.5:
        progress = (chest_lift - 1.2) / 0.3
        score = round(100.0 - 50.0 * progress, 1)
    else:
        score = 50.0
    passed = chest_lift >= 0.3
    return {
        "step": 2, "name": "Chest Lifted",
        "passed": passed, "score": score,
        "issue": None if passed else
                 "Chest is not lifted - inhale and gently raise your head and chest",
        "cue": "Lift your chest off the floor as you inhale, head following",
        "not_visible": False,
    }


def check_backbend_angle(features, visible=True):
    if not visible:
        return _not_visible(3, "Backbend Angle", "torso (shoulders and hips)",
                            "Create a smooth arc through your spine")
    angle = features["torso_angle_from_horizontal"]
    if angle < 10:
        score = 0.0
    elif angle < 25:
        progress = (angle - 10) / 15
        score = round(100.0 * progress ** 2, 1)
    elif angle <= 50:
        score = 100.0
    elif angle <= 75:
        progress = (angle - 50) / 25
        score = round(100.0 - 70.0 * progress, 1)
    else:
        score = 20.0
    passed = 15 <= angle <= 60

    if angle < 15:
        issue = "Lift higher - the spine is not arching enough"
    elif angle > 60:
        issue = "Too lifted - ease off; this looks more like Upward Dog"
    else:
        issue = None

    return {
        "step": 3, "name": "Backbend Angle",
        "passed": passed, "score": score,
        "issue": issue,
        "cue": "Open your chest forward, creating a smooth arc through your spine",
        "not_visible": False,
    }


def check_arms_elbows(features, visible=True):
    if not visible:
        return _not_visible(4, "Arms & Elbows", "arms (shoulders, elbows, wrists)",
                            "Keep elbows bent and close to your ribs as you rise")
    elbow_angle = features["elbow_angle"]
    if 80 <= elbow_angle <= 160:
        score = 100.0
        passed = True
        issue = None
    elif elbow_angle > 160 and elbow_angle <= 175:
        score = 65.0
        passed = False
        issue = "Arms locked straight - bend elbows slightly for classic Cobra (vs Upward Dog)"
    elif elbow_angle > 175:
        score = 35.0
        passed = False
        issue = "Elbows are locked - keep a slight bend to protect the joints"
    elif elbow_angle >= 60:
        score = 70.0
        passed = False
        issue = "Elbows too bent - extend a bit more for a fuller lift"
    else:
        score = round(score_value(60 - elbow_angle, 0.0, 40.0, "quadratic"), 1)
        passed = False
        issue = "Elbows are collapsed - press the floor away to lift"
    return {
        "step": 4, "name": "Arms & Elbows",
        "passed": passed, "score": score,
        "issue": issue,
        "cue": "Bend elbows close to your ribs, palms beside the chest, press into the floor",
        "not_visible": False,
    }


def check_head_neck(features, visible=True):
    if not visible:
        return _not_visible(5, "Head & Neck", "head and shoulders",
                            "Maintain a long neck, gaze gently forward or upward")
    head_lift = features["head_lift_from_shoulder"]
    if head_lift < -0.05:
        score = 30.0
        passed = False
        issue = "Head is dropped - gently lift your gaze forward"
    elif head_lift < 0.05:
        score = round(100.0 * max(0, head_lift / 0.05) ** 2, 1) if head_lift > 0 else 35.0
        passed = False
        issue = "Lengthen the neck and look slightly forward or up"
    elif head_lift <= 0.30:
        score = 100.0
        passed = True
        issue = None
    elif head_lift <= 0.45:
        progress = (head_lift - 0.30) / 0.15
        score = round(100.0 - 50.0 * progress, 1)
        passed = False
        issue = "Head tilted back too far - relax the neck, keep it long"
    else:
        score = 30.0
        passed = False
        issue = "Head crunched back - relax and lengthen the neck"
    return {
        "step": 5, "name": "Head & Neck",
        "passed": passed, "score": score,
        "issue": issue,
        "cue": "Maintain a long neck - gaze gently forward or slightly upward",
        "not_visible": False,
    }


def check_legs_extended(features, visible=True):
    if not visible:
        return _not_visible(6, "Legs Extended", "legs (hips, knees, ankles)",
                            "Extend your legs straight back, tops of feet on the mat")
    knee_bend = features["knee_bend"]
    if knee_bend >= 170:
        score = 100.0
    elif knee_bend >= 130:
        progress = (knee_bend - 130) / 40
        score = round(100.0 * progress ** 2, 1)
    else:
        score = 0.0
    passed = knee_bend >= 160
    return {
        "step": 6, "name": "Legs Extended",
        "passed": passed, "score": score,
        "issue": None if passed else
                 "Legs are bent - extend them straight back with feet together",
        "cue": "Extend your legs straight back, tops of feet on the mat",
        "not_visible": False,
    }


STEP_WEIGHTS = {1: 0.10, 2: 0.20, 3: 0.25, 4: 0.15, 5: 0.15, 6: 0.15}


def validate_pose(features, step_visibility=None):
    if step_visibility is None:
        step_visibility = {i: True for i in range(1, 7)}

    step_results = [
        check_pelvis_on_floor(features, step_visibility.get(1, True)),
        check_chest_lifted(features, step_visibility.get(2, True)),
        check_backbend_angle(features, step_visibility.get(3, True)),
        check_arms_elbows(features, step_visibility.get(4, True)),
        check_head_neck(features, step_visibility.get(5, True)),
        check_legs_extended(features, step_visibility.get(6, True)),
    ]

    # not_visible -> hidden + substituted with 50
    for s in step_results:
        if s.get("not_visible"):
            s["hide_from_ui"] = True
            s["effective_score"] = 50.0
        else:
            s["hide_from_ui"] = False
            s["effective_score"] = s["score"]

    base_score = 0.0
    for s in step_results:
        s["weight"] = STEP_WEIGHTS[s["step"]]
        base_score += s["effective_score"] * s["weight"]

    worst = min(s["effective_score"] for s in step_results)
    very_bad = sum(1 for s in step_results if s["effective_score"] < 20)
    critical = sum(1 for s in step_results if s["effective_score"] < 40)

    final_score = base_score
    if very_bad >= 2:
        final_score *= 0.60
    elif very_bad >= 1:
        final_score *= 0.85
    elif critical >= 2:
        final_score *= 0.90

    if worst < 50:
        final_score = min(final_score, 82.0)
    if worst < 30:
        final_score = min(final_score, 65.0)
    if worst < 15:
        final_score = min(final_score, 50.0)

    final_score = int(round(final_score))
    final_score = max(0, min(100, final_score))

    issues = [s["issue"] for s in step_results
              if s["issue"] and not s.get("hide_from_ui")]

    return {
        "final_score": final_score,
        "steps": step_results,
        "issues": issues,
    }

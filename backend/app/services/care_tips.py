"""General, conservative care guidance per wound type.

Content is educational and adapted from public patient-information pages (NHS, Mayo Clinic,
American Academy of Dermatology). Team: verify each tip against a cited source before the demo.
"""

from __future__ import annotations

GENERAL_RED_FLAGS = [
    "Seek medical care urgently if redness spreads, the wound smells bad, pus appears, "
    "or you develop a fever.",
]

TIPS: dict[str, list[str]] = {
    "abrasion": [
        "Rinse gently with clean running water to remove dirt.",
        "Cover with a non-stick dressing and keep the area moist with petroleum jelly.",
        "Change the dressing daily or when it gets wet or dirty.",
    ],
    "bruise": [
        "Apply a cold pack wrapped in cloth for 15-20 minutes at a time during the first day.",
        "Rest and raise the area if possible.",
        "See a doctor for bruises that appear without injury or do not fade within 2 weeks.",
    ],
    "burn": [
        "Cool the burn under cool (not ice-cold) running water for 20 minutes.",
        "Do not apply ice, butter, or toothpaste. Do not pop blisters.",
        "Cover loosely with cling film or a sterile non-fluffy dressing.",
        "Large, deep, facial, hand, or genital burns need emergency care.",
    ],
    "cut": [
        "Apply firm pressure with a clean cloth until bleeding stops.",
        "Clean with water and cover with a sterile dressing.",
        "Deep or gaping cuts may need stitches; check your tetanus vaccination status.",
    ],
    "laceration": [
        "Apply firm pressure to stop bleeding and keep the wound clean.",
        "Jagged or deep lacerations usually need professional closure within hours.",
        "Check your tetanus vaccination status.",
    ],
    "diabetic": [
        "Check both feet every day, including between the toes.",
        "Keep weight off the ulcer (offloading) as advised by your care team.",
        "Keep blood sugar in your target range; it directly affects healing.",
        "Diabetic foot ulcers should be reviewed regularly by a clinician.",
    ],
    "pressure": [
        "Change position at least every 2 hours to relieve pressure on the area.",
        "Use pressure-relieving cushions or mattresses.",
        "Keep skin clean and dry, and maintain good nutrition and hydration.",
    ],
    "venous": [
        "Use compression therapy only as prescribed by your clinician.",
        "Raise your legs above heart level when resting.",
        "Walk regularly to help blood flow in the legs.",
    ],
    "surgical": [
        "Follow your surgeon's dressing instructions and keep the incision dry as advised.",
        "Do not remove stitches or strips yourself.",
        "Report opening of the wound edges or increasing redness to your surgical team.",
    ],
    "normal": [
        "No wound was detected in this photo. Make sure the wound is centred and in focus.",
    ],
}

KEYWORDS = {
    "abrasion": "abrasion",
    "bruise": "bruise",
    "burn": "burn",
    "cut": "cut",
    "laceration": "laceration",
    "laseration": "laceration",
    "diabetic": "diabetic",
    "pressure": "pressure",
    "venous": "venous",
    "surgical": "surgical",
    "normal": "normal",
}


def normalize_type(label: str | None) -> str | None:
    if not label:
        return None
    lowered = label.lower()
    for keyword, key in KEYWORDS.items():
        if keyword in lowered:
            return key
    return None


def care_tips(wound_type: str | None) -> list[str]:
    key = normalize_type(wound_type)
    tips = list(TIPS.get(key, [])) if key else []
    return tips + GENERAL_RED_FLAGS

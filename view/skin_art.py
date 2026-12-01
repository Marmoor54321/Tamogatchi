from model.enums import PetMood, SkinId
from view.common import MOOD_CAPTIONS, SKIN_NAMES, MessageStyle, skin_name

SKIN_ART = {
    SkinId.CLASSIC: {
        "name": SKIN_NAMES[SkinId.CLASSIC],
        "lines": ["({f})", "/| |\\"],
        "faces": {
            PetMood.HAPPY: "^o^",
            PetMood.SAD: "T_T",
            PetMood.SLEEPY: "-_-",
            PetMood.DEAD: "X_X",
        },
    },
    SkinId.KOTEK: {
        "name": SKIN_NAMES[SkinId.KOTEK],
        "lines": [" /\\_/\\ ", "( {f} )", " > ^ < "],
        "faces": {
            PetMood.HAPPY: "^.^",
            PetMood.SAD: "T.T",
            PetMood.SLEEPY: "-.-",
            PetMood.DEAD: "x.x",
        },
    },
    SkinId.KROLIK: {
        "name": SKIN_NAMES[SkinId.KROLIK],
        "lines": [" (\\_/) ", " ({f}) ", '(")(")'],
        "faces": {
            PetMood.HAPPY: "^.^",
            PetMood.SAD: "T.T",
            PetMood.SLEEPY: "-.-",
            PetMood.DEAD: "x.x",
        },
    },
    SkinId.ROBOT: {
        "name": SKIN_NAMES[SkinId.ROBOT],
        "lines": [" .-T-. ", "[ {f} ]", " /|_|\\ "],
        "faces": {
            PetMood.HAPPY: "^_^",
            PetMood.SAD: ";_;",
            PetMood.SLEEPY: "-_-",
            PetMood.DEAD: "x_x",
        },
    },
}

MOODS = {
    PetMood.HAPPY: (MOOD_CAPTIONS[PetMood.HAPPY], MessageStyle.GOOD),
    PetMood.SAD: (MOOD_CAPTIONS[PetMood.SAD], MessageStyle.WARN),
    PetMood.SLEEPY: (MOOD_CAPTIONS[PetMood.SLEEPY], MessageStyle.SLEEPY),
    PetMood.ASLEEP: (MOOD_CAPTIONS[PetMood.ASLEEP], MessageStyle.SLEEPY),
    PetMood.DEAD: (MOOD_CAPTIONS[PetMood.DEAD], MessageStyle.BAD),
}


def blink_face(face):
    if len(face) < 2:
        return face
    return "-" + face[1:-1] + "-"


ZZ_WIDTH = 3


def render_skin(skin_id, mood, blink=False, zz="zZ"):
    art = SKIN_ART.get(skin_id, SKIN_ART[SkinId.CLASSIC])
    faces = art["faces"]
    face_mood = PetMood.SLEEPY if mood == PetMood.ASLEEP else mood
    face = faces.get(face_mood, faces[PetMood.HAPPY])
    if blink and mood in (PetMood.HAPPY, PetMood.SAD):
        face = faces.get("blink") or blink_face(face)
    lines = [line.replace("{f}", face) for line in art["lines"]]
    width = max(len(line) for line in lines)
    lines = [line.center(width) for line in lines]
    if mood in (PetMood.SLEEPY, PetMood.ASLEEP):
        lines = [
            line + (zz.ljust(ZZ_WIDTH) if "{f}" in src else " " * ZZ_WIDTH)
            for line, src in zip(lines, art["lines"])
        ]
    return lines

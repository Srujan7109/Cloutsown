import pytest

from stations.script.validator import ScriptValidationError, validate_script


def valid_script():
    words = ["word"] * 100
    words[0] = "Tonight,"
    return {
        "hook": "Tonight, the door opened by itself.",
        "narration": " ".join(words),
        "caption_text": "A strange night",
        "hashtags": ["#story"],
        "estimated_duration_sec": 999,
    }


def test_validates_and_computes_duration_instead_of_trusting_model():
    script = validate_script(valid_script())
    assert script["estimated_duration_sec"] == 40


def test_rejects_narration_outside_word_range():
    data = valid_script()
    data["narration"] = "short story"
    with pytest.raises(ScriptValidationError, match="2 words"):
        validate_script(data)


def test_rejects_missing_or_empty_hook():
    data = valid_script()
    del data["hook"]
    with pytest.raises(ScriptValidationError, match="Missing required"):
        validate_script(data)
    data = valid_script()
    data["hook"] = "  "
    with pytest.raises(ScriptValidationError, match="non-empty"):
        validate_script(data)


def test_rejects_hashtags_that_are_not_a_list():
    data = valid_script()
    data["hashtags"] = "#story"
    with pytest.raises(ScriptValidationError, match="list"):
        validate_script(data)

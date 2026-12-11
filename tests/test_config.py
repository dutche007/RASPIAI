import config


def test_model_default():
    assert config.GEMINI_LIVE_MODEL == "gemini-3.8-live"


def test_sample_rates():
    assert config.INPUT_SAMPLE_RATE == 16000
    assert config.OUTPUT_SAMPLE_RATE == 24000

p = "phase4_test.py"
s = open(p).read()
old = 'config = types.LiveConnectConfig(response_modalities=["AUDIO"], speech_config=voice_cfg, realtime_input_config=rti, input_audio_transcription=types.AudioTranscriptionConfig(), output_audio_transcription=types.AudioTranscriptionConfig())'
new = '''system_instruction=types.Content(
            parts=[
                types.Part(
                    text=(
                        "Speak in a smooth, warm, relaxed, lower-pitched male style, "
                        "with natural pacing. Avoid sounding overly formal or excited."
                    )
                )
            ]
        )
        config = types.LiveConnectConfig(response_modalities=["AUDIO"], speech_config=voice_cfg, realtime_input_config=rti, system_instruction=system_instruction, input_audio_transcription=types.AudioTranscriptionConfig(), output_audio_transcription=types.AudioTranscriptionConfig())'''
assert old in s, "pattern not found"
s = s.replace(old, new)
# Also revert voice to Charon since algieba is invalid
s = s.replace('voice_name="algieba"', 'voice_name="Charon"')
open(p, "w").write(s)
print("done")

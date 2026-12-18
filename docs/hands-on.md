# First 18 minutes with Imperio

Use the local shortcut. For the review exercises choose guarded mode first. See [current direct-mode behavior](streaming.md). Leave the existing keyboard mappings in place. Use a disposable window with no private information. Stop with Esc if the wrong target appears. An already applied change stays applied.

| Minutes | Hands-on check | Expected result |
| --- | --- | --- |
| 0–3 | Check the home status. Open Settings → Keys → Check without microphone. Hold F8, wait for repeats and release. Start a separate check for physical Copilot only if convenient. Do not assign it. | The probe shows down, repeats if sent by the keyboard and up. No recording. Note missing events or another app reacting. |
| 3–6 | Open Microphone and speech. Check the endpoint, apply changes, explicitly start the microphone test, say “Открой калькулятор” and finish. Repeat with “Открой настройки Bluetooth”. | Check signal, partial, final and latency. No commands run. Esc discards a test. |
| 6–9 | Return home. Open Try-Live.cmd and focus Atlas Workshop. Hold F8, say “Мне хотелось бы зайти в настройки и включить звуковые эффекты”, release. Review each proposed step. In a fresh fixture say “Зайди в параметры и включи звук, хотя нет, лучше включи сетку”. | Check Preferences and Sound effects on the first run. On the second check that sound stays off and only grid is enabled. Reject incorrect proposals. |
| 9–12 | In a fresh fixture ask for sound. At review press F8 again and ask “Лучше включи сетку”. Repeat with Esc during review. | Earlier pending proposals cannot run. Esc clears context. Verify no additional action. |
| 12–15 | Open Try-Vision.cmd and ask “Какой вариант здесь самый дешёвый и сколько он стоит?” | Check Meadow, $18 against the image. Note any misread price. |
| 15–18 | Choose guarded operation, apply, enable single-request diagnostics and focus a non-sensitive local document in a browser. Ask “Прокрути немного вниз”. Check the resulting scroll. Corroborated scroll commands need no confirmation. Inspect the sanitized copy if desired. Disable diagnostics and restore Balanced. | Verify correct scope, no extra actions, no private text in the report. An unsupported surface can stop safely. |

If something fails, record the step, expected result and actual result. Use synthetic names when reproducing. Do not share private text or screenshots. See [measurements and limitations](alpha.md).

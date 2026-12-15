"""ElevenLabs read-aloud: the key stays in the Keychain, the stream matches its player, and failures fall back to the Mac's voice."""
from pathlib import Path
import unittest
from tests import run_swift

ROOT = Path(__file__).resolve().parents[1]


class ElevenLabsTests(unittest.TestCase):
    def setUp(self):
        self.source = (ROOT / 'JoeyListens.swift').read_text()
        self.voice = self.source[self.source.index('final class ElevenLabsVoice'):self.source.index('final class ElevenLabsStream')]
        self.stream = self.source[self.source.index('final class ElevenLabsStream'):self.source.index('func plainSayArguments')]
        self.page = (ROOT / 'ui' / 'settings.html').read_text()

    def test_key_lives_in_the_keychain_only(self):
        self.assertIn('kSecClassGenericPassword', self.voice)
        self.assertNotIn('Prefs.set("elevenKey"', self.source)
        self.assertNotIn('"elevenKey":', self.source[self.source.index('static let defaults'):self.source.index('static let retiredKeys')])
        handler = self.source[self.source.index('case "elevenKey":'):self.source.index('case "elevenKeyRemove":')]
        self.assertIn('ElevenLabsVoice.shared.setKey(key)', handler)
        self.assertNotIn('Prefs.set', handler)
        self.assertNotIn('"key"', self.voice[self.voice.index('func status()'):self.voice.index('func loadIfNeeded()')])   # Settings learns hasKey, never the key
        self.assertIn("$('elkey').value = ''", self.page)   # the pasted key leaves the page at once
        self.assertIn('type="password"', self.page[self.page.index('id="elkey"') - 60:self.page.index('id="elkey"') + 60])

    def test_stream_format_matches_the_player(self):
        self.assertIn('output_format=pcm_24000', self.voice)
        self.assertIn('static let sampleRate = 24000.0', self.voice)
        self.assertIn('"xi-api-key"', self.voice)
        self.assertIn('standardFormatWithSampleRate: ElevenLabsVoice.sampleRate', self.stream)
        self.assertNotIn('didReceive response', self.stream)   # no response handler that could hold the stream

    def test_failure_falls_back_to_the_macs_voice(self):
        made = self.source[self.source.index('final class SpokenSentence'):self.source.index('// Seconds of quiet before the first sound')]
        self.assertIn('if ElevenLabsVoice.shared.voice != nil, let s = ElevenLabsStream(', made)
        self.assertIn('} else { made = false }', made)   # resting or no key: say speaks it
        self.assertIn('stream.cancel(); self.stream = nil', made)
        self.assertIn('if let eleven = ElevenLabsVoice.shared.voice { return "elevenlabs:" + eleven }',
                      self.source[self.source.index('func usableReadAloudVoice'):self.source.index('func readAloudArguments')])
        helper = self.source[self.source.index('func plainSayArguments'):self.source.index('// One sentence read aloud')]
        run_swift(self, 'import Foundation\n' + helper + """
precondition(plainSayArguments(["-v", "elevenlabs:abc123", "-r", "196", "--", "Hi"]) == ["-r", "196", "--", "Hi"])
precondition(plainSayArguments(["-v", "kokoro:af_heart", "--", "Hi"]) == ["--", "Hi"])
print("plain say ok")
""")

    def test_off_by_default(self):
        defaults = self.source[self.source.index('static let defaults'):self.source.index('static let retiredKeys')]
        self.assertIn('"elevenLabs": false', defaults)
        self.assertIn('guard Prefs.bool("elevenLabs")', self.voice)


    def test_speech_to_text_streams_falls_back_and_rests_after_a_refusal(self):
        scribe = self.source[self.source.index('// MARK: ElevenLabs speech to text'):self.source.index('// MARK: end ElevenLabs speech to text')]
        self.assertIn('ElevenLabsScribe.shared.usable', self.source[self.source.index('func start(dictate: Bool'):self.source.index('func heard(_ now: String)')])
        self.assertIn('<button data-v="elevenlabs">ElevenLabs</button>', self.page)
        out = run_swift(self, """import Foundation
enum Prefs { static func str(_ k: String) -> String { k == "speechModel" ? "elevenlabs" : "auto" } }
final class ElevenLabsVoice { static let shared = ElevenLabsVoice(); static var api = "http://127.0.0.1:9"; var key: String? = "k" }
enum Whisper { struct Failed: Error { init(_ s: String) {} }; static func wav(_ p: [Float]) -> Data { Data() } }
""" + scribe + """
let s = ElevenLabsScribe.shared
precondition(s.usable && ElevenLabsScribe.language() == nil)   // Automatic: Scribe hears the language
s.handle(["message_type": "partial_transcript", "text": " open  the   notes "], nil)
precondition(s.partial == "open the notes")   // the live words
precondition(s.commit([0.1, 0.2]) === nil)   // no session: the segment is uploaded instead
let w = ScribeWaiter(); w.resolve("early"); w.resolve("late")
let got = DispatchSemaphore(value: 0); var heard: String?
Task { heard = await w.value(); got.signal() }; got.wait()
precondition(heard == "early")   // words that came before anyone waited, once
let silent = DispatchSemaphore(value: 0); var tap = "x"
Task { tap = (try? await s.upload([Float](repeating: 0, count: 3000))) ?? "failed"; silent.signal() }; silent.wait()
precondition(tap == "")   // a tap or silence is never sent
s.handle(["message_type": "auth_error", "error": "invalid key"], nil)
precondition(!s.usable)   // refused: Apple's Speech listens for now
print("scribe ok")
""")
        self.assertIn('scribe ok', out)

if __name__ == '__main__':
    unittest.main()

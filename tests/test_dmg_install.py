"""A DMG copy sets itself up the way build.sh would (Dec 16): a friend's Mac showed no setup, quit at every permission
switch and flashed Chrome windows. Source checks only: no swiftc, window or browser here."""
from pathlib import Path
import plistlib
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SWIFT = (ROOT / 'JoeyListens.swift').read_text()
INSTALL = SWIFT.split('enum Install {', 1)[1].split('\n}\n', 1)[0]
PAGE = (ROOT / 'ui/onboarding.html').read_text()


class InstallTests(unittest.TestCase):
    def test_only_dmg_copies_set_themselves_up(self):
        self.assertIn('(Bundle.main.object(forInfoDictionaryKey: "JoeyListensSource") as? String) == ""', INSTALL)   # build.sh records its folder
        self.assertIn('environment["JOEYLISTENS_DIR"] == nil', INSTALL)
        prepare = INSTALL.split('static func prepare() {', 1)[1].split('\n    }', 1)[0]
        self.assertTrue(prepare.strip().startswith('guard fromDMG else { return }'))
        self.assertLess(prepare.index('moveToApplications()'), prepare.index('cleanPermissionsIfNewSignature()'))
        self.assertLess(prepare.index('cleanPermissionsIfNewSignature()'), prepare.index('keepAliveByLaunchd()'))

    def test_runs_after_the_one_copy_lock_and_before_setup_opens(self):
        lock = SWIFT.index('let lockFD = open(')
        call = SWIFT.index('Install.prepare()\nMoveIn.once')
        setup = SWIFT.index('let onboarding = Onboarding()')
        self.assertLess(lock, call); self.assertLess(call, setup)

    def test_launchd_brings_it_back_after_a_permission_quit(self):
        body = INSTALL.split('return """', 1)[1].split('"""', 1)[0]
        text = '\n'.join(l[8:] for l in body.split('\n')).replace('\\(label)', 'com.joeylistens.app')
        text = text.replace('\\(esc(exe))', '/Applications/JoeyListens.app/Contents/MacOS/JoeyListens').replace('\\(esc(NSHomeDirectory()))', '/Users/x')
        plist = plistlib.loads(text.strip().encode())
        self.assertEqual(plist['Label'], 'com.joeylistens.app')
        self.assertEqual(plist['KeepAlive'], {'SuccessfulExit': False})   # Quit stays quit; a kill by macOS comes back
        self.assertTrue(plist['RunAtLoad'])
        self.assertLessEqual(plist['ThrottleInterval'], 2)   # launchd's default 10 s felt like it had quit
        keep = INSTALL.split('static func keepAliveByLaunchd() {', 1)[1]
        self.assertIn('guard !byLaunchd else { return }', keep)
        self.assertIn('["bootstrap", "gui/\\(getuid())", agent]) == 0 || run("/bin/launchctl", ["kickstart"', keep)
        self.assertIn('exit(0)', keep.split('kickstart', 1)[1].split('\n    }', 1)[0])   # hands over only when launchd took it

    def test_moves_out_of_the_disk_image_after_asking(self):
        move = INSTALL.split('static func moveToApplications() {', 1)[1].split('\n    }\n', 1)[0]
        for where in ('"/Volumes/"', '"/AppTranslocation/"', '"/Downloads/"'): self.assertIn(where, move)
        self.assertIn('a.runModal() == .alertFirstButtonReturn else { exit(0) }', move)
        self.assertIn('trashItem', move); self.assertNotIn('removeItem', move)   # an older copy goes to the Trash, never away for good

    def test_new_signer_clears_stale_rows_once(self):
        clean = INSTALL.split('static func cleanPermissionsIfNewSignature() {', 1)[1].split('\n    }\n', 1)[0]
        self.assertIn('d.string(forKey: "signedBy") != now else { return }', clean)
        self.assertIn('before != nil || d.object(forKey: "onboarded") != nil', clean)   # a Mac that never had it: nothing to clear
        self.assertIn('run("/usr/bin/tccutil", ["reset", s, label])', clean)
        self.assertIn('d.set("perms", forKey: "setupPage")', clean)
        self.assertIn('SecCodeCopyDesignatedRequirement', INSTALL)   # what macOS checks a privacy row against
        self.assertIn('else if Install.fromDMG && !Install.coreGranted { UserDefaults.standard.set("perms", forKey: "setupPage")', SWIFT)

    def test_no_python_means_apples_tools_first_not_a_popup_per_call(self):
        self.assertIn('URL(fileURLWithPath: Install.hasTools ? "/bin/sh" : "/usr/bin/false")', SWIFT)
        plan = SWIFT.split('    static func plan(_ done:', 1)[1].split('\n    }\n', 1)[0]
        self.assertIn('guard Install.hasTools else', plan)
        self.assertIn('"need": "tools"', plan)
        self.assertIn('if need == "tools" { Install.run("/usr/bin/xcode-select", ["--install"])', SWIFT)
        self.assertIn("tools: 'Install'", PAGE)


class ChromeTests(unittest.TestCase):
    def test_one_try_per_click_with_macos_asked_first(self):
        chrome = SWIFT.split('        case "chrome":   // verifies page scripting', 1)[1].split('        default: break', 1)[0]
        self.assertIn('guard !chromeBusy', chrome)
        self.assertLess(chrome.index('Apps.check($0.0, ask: true)'), chrome.index('py(["--allow-js"])'))
        self.assertIn('AXIsProcessTrusted()', chrome)
        self.assertEqual(chrome.count('py(["--allow-js"])'), 1)

    def test_setup_offers_chrome_as_an_optional_row(self):
        self.assertIn('<div class="list r" id="opt" hidden></div>', PAGE)
        self.assertIn('Chrome pages (optional)', PAGE)
        self.assertIn("$('opt').hidden = !s.hasChrome; $('p-chrome').classList.toggle('ok', !!s.chrome);", PAGE)
        rows = re.findall(r"\['(\w+)', '[^']+', '[^']+', 'rgb", PAGE.split('const P = [', 1)[1].split('];', 1)[0])
        self.assertNotIn('chrome', rows)   # "Mac access is ready" never waits on it
        self.assertIn('"hasChrome": NSWorkspace.shared.urlForApplication(withBundleIdentifier: "com.google.Chrome") != nil', SWIFT)


class WorkflowTests(unittest.TestCase):
    def test_dmg_is_marked_and_signed_the_same_way_each_time(self):
        run = (ROOT / '.github/workflows/dmg.yml').read_text()
        self.assertIn('plutil -replace JoeyListensSource -string ""', run)
        self.assertIn('codesign -s "$ID" --keychain "$KC" --force "$APP"', run)
        self.assertIn("--requirements '=designated => identifier \"com.joeylistens.app\"'", run)
        self.assertIn('How to open JoeyListens.txt', run)
        self.assertIn('Open Anyway', run)
        self.assertIn('permissions:\n  contents: read\n', run)
        # Only the separate attach job may write (to the release), and only when run by hand with attach ticked.
        attach = run[run.index('\n  attach:\n'):]
        self.assertIn("if: github.event_name == 'workflow_dispatch' && inputs.attach", attach)
        self.assertIn('contents: write', attach)
        self.assertNotIn('contents: write', run[:run.index('\n  attach:\n')])


if __name__ == '__main__':
    unittest.main()

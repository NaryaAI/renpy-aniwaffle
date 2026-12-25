"""python3 -m unittest discover tests   (no key, no network, no credits)"""
import contextlib
import http.server
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
import wave
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aniwaffle_voice as av

TAB = "\n".join("\t".join(row) for row in [
    ["Identifier", "Character", "Dialogue", "Filename", "Line Number", "Ren'Py Script"],
    ["start_1", "n", "こんにちは！{w} 元気？", "game/script.rpy", "3", 'n happy "[what]" with dissolve'],
    ["start_2", "k", "録音済み。", "game/script.rpy", "6", 'k "[what]"'],
    ["start_3", "", "夜になった。", "game/script.rpy", "7", '"[what]"'],
    ["start_4", "n", "ねえ、[player]。", "game/script.rpy", "8", 'n "[what]"'],
    ["start_5", "extend n", "……", "game/script.rpy", "9", 'extend "[what]"'],
    ["<menu caption>", "", "はい", "game/script.rpy", "11", "[what]"],
])
SCRIPT = 'label start:\n\n    n happy "..."\n    voice "k1.ogg"\n    # take two\n    k "..."\n'


class Text(unittest.TestCase):
    def test_what_the_voice_says(self):
        for shown, said in {
            "{i}Hi{/i} there{w=.5}{nw}": "Hi there",
            "{rb}東京{/rb}{rt}とうきょう{/rt}へ": "とうきょうへ",
            "【明日｜あす】ね": "あすね",
            "[[Enter] <3 \\o/": "\\[Enter] \\<3 \\\\o/",
            "Write {{name} here, {{{b}now{/b}.": "Write {name} here, {now.",
            "見て{alt}(絵){/alt}": "見て",
            "Hi [name]": None,
        }.items():
            self.assertEqual(av.spoken(shown), said)

    def test_only_waffle_tags_are_tags(self):
        for written, sent in {
            "[NASA]": "\\[NASA]",
            "Press [Enter]": "Press \\[Enter]",
            "a<b and c>d": "a\\<b and c>d",
            "[笑]": "\\[笑]",
            "[happy] <laughing>": "\\[happy] \\<laughing>",
            "C:\\path": "C:\\\\path",
            "[docs](https://example.org)": "\\[docs](https://example.org)",
            "\\[1] \\<b> \\\\": "\\[1] \\<b> \\\\",
            "<happy><whispering>Hi</whispering></happy>": "<happy><whispering>Hi</whispering></happy>",
            "[laughing]<left:near>Hi</left:near>": "[laughing]<left:near>Hi</left:near>",
        }.items():
            self.assertEqual(av.for_waffle(written), sent)

    def test_attributes_become_tags(self):
        emotions = {"happy": "happy", "shy": "embarrassed whispering", "loud": "shouting"}
        self.assertEqual(av.attributes('extend @ happy -hat "[what]"', "extend n"), ["happy"])
        self.assertEqual(av.direct("a", ["shy", "happy"], emotions),
                         "<embarrassed><whispering>a</whispering></embarrassed>")
        self.assertEqual(av.direct("a", ["hat"], emotions), "a")


class Server(http.server.BaseHTTPRequestHandler):
    """A stand-in for Aniwaffle. `answers` is a list of (status, headers, body), the last one repeats."""
    protocol_version = "HTTP/1.1"

    def reply(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.server.seen.append((self.path, dict(self.headers)))
        if len(self.server.seen) > 60:  # a loop without end: no answer any more
            self.close_connection = True
            return
        answers = self.server.answers
        status, headers, body = answers.pop(0) if len(answers) > 1 else answers[0]
        self.send_response(status)
        for name, value in {"Content-Length": str(len(body)), **headers}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    do_GET = do_POST = reply

    def log_message(self, *_):
        pass


def error(status, code, detail="", retryable=False, **headers):
    return status, headers, json.dumps({"code": code, "detail": detail, "retryable": retryable}).encode()


class Request(unittest.TestCase):
    def setUp(self):
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server)
        self.server.seen = []
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.address = f"http://127.0.0.1:{self.server.server_port}"
        patch = mock.patch.object(av, "API", self.address)
        patch.start()
        self.addCleanup(patch.stop)
        self.pauses = []
        patch = mock.patch.object(av.Pace, "sleep", self.sleep)
        patch.start()
        self.addCleanup(patch.stop)

    def sleep(self, seconds):
        self.pauses.append(round(seconds))
        self.assertLess(len(self.pauses), 60, "a loop without end")
        for pace in self.paces:
            pace.until = 0

    paces = ()

    def ask(self, *answers, body=None, pace=None, **more):
        self.server.answers = list(answers)
        self.paces = [pace] if pace else []
        return av.request("awp_secret", "/x", body, pace, **more)

    def refused(self, *answers, **more):
        with self.assertRaises(av.Refused) as caught:
            self.ask(*answers, **more)
        return caught.exception

    def keys(self):
        return [headers.get("Idempotency-Key") for _, headers in self.server.seen]

    def test_every_call_names_the_tool_and_its_version(self):
        self.ask((200, {}, b"{}"))
        self.assertEqual(self.server.seen[0][1]["X-Aniwaffle-Client"], f"renpy/{av.VERSION}")

    def test_a_redirect_is_refused(self):
        for body in (None, {"text": "a"}):
            for status in (301, 302, 303, 307, 308):
                self.server.seen.clear()
                refused = self.refused((status, {"Location": self.address + "/other"}, b""), body=body)
                self.assertEqual((refused.status, [path for path, _ in self.server.seen]), (status, ["/x"]))

    def test_an_error_shows_its_reason_but_never_the_key(self):
        shown = str(self.refused(error(400, "invalid_request", "bad \x1b[31m awp_secret\r\n" + "x" * 1000)))
        self.assertIn("400 invalid_request: bad [31m [key] xxx", shown)
        self.assertLess(len(shown), 350)
        self.assertNotIn("awp_secret", shown)
        self.assertTrue(shown.isprintable())

    def test_a_key_that_cannot_be_a_key_is_refused_before_any_request(self):
        for key in ("awp_a b", "awp_a\nb", "awp_é", "awp_a\x07b"):
            with mock.patch.dict(os.environ, ANIWAFFLE_API_KEY=key), self.assertRaises(av.Stop) as stop:
                av.get_key()
            self.assertNotIn(key, str(stop.exception))

    def test_a_lost_answer_a_429_and_a_503_keep_one_idempotency_key(self):
        pace = av.Pace()
        answers = [(200, {"Content-Length": "9"}, b"1234"), error(429, "rate_limited", retryable=True),
                   error(503, "busy", retryable=True), (200, {}, b"ok")]
        self.assertEqual(self.ask(*answers, body={}, pace=pace), b"ok")
        self.assertEqual((len(self.keys()), len(set(self.keys()))), (4, 1))

    def test_a_result_that_is_gone_is_not_ordered_again(self):
        gone = error(410, "idempotency_result_unavailable", "It expired.")
        refused = self.refused((200, {"Content-Length": "9"}, b"1234"), gone, (200, {}, b"ok"), body={})
        self.assertEqual((refused.status, len(self.keys()), len(set(self.keys()))), (410, 2, 1))
        self.assertEqual(refused.status, 410)

    def test_a_cut_or_endless_answer_is_no_answer(self):
        self.assertEqual(self.refused((200, {"Content-Length": "9"}, b"1234")).status, 0)
        self.assertEqual(self.refused((200, {}, b"12345"), limit=4).status, -1)

    def test_six_pauses_in_a_row_stop_the_run(self):
        pace = av.Pace()
        busy = error(429, "rate_limited", retryable=True, **{"Retry-After": "7"})
        self.assertEqual(self.refused(busy, body={}, pace=pace).status, 429)
        self.assertEqual((len(self.server.seen), self.pauses), (7, [7, 7, 7, 8, 16, 32]))
        self.assertEqual(self.ask(busy, (200, {}, b"ok"), pace=(pace := av.Pace())), b"ok")
        self.assertEqual(pace.waits, 0)

    def test_one_pause_counts_once_for_all_workers(self):
        pace = av.Pace()
        self.assertTrue(all(pace.busy(5) for _ in range(20)))
        self.assertEqual(pace.waits, 1)

    def test_only_voices_that_waffle_can_speak_with(self):
        both = ["pcm_24000", "pcm_48000"]
        voices = [{"id": "ours", "output_formats": both}, {"id": "old"}, {"id": "other", "output_formats": ["pcm_24000"]},
                  {"id": "none", "output_formats": []}]
        self.server.answers = [(200, {}, json.dumps({"voices": voices}).encode())]
        self.assertEqual(list(av.get_voices("k")), ["ours", "old"])
        for broken in (b"[]", b"{}", b"<html>", b'{"voices": [1]}'):
            self.server.answers = [(200, {}, broken)]
            with self.assertRaises(av.Stop):
                av.get_voices("k")

    def test_empty_or_odd_audio_is_not_saved(self):
        for audio in (b"", b"123"):
            self.server.answers = [(200, {}, audio)]
            saver = mock.Mock(**{"order.return_value": "number"})
            line = {"id": "l", "text": "a", "voice": "v", "model": "m", "key": "k", "path": Path("a.wav")}
            with self.assertRaises(av.Refused):
                av.generate("k", line, saver, av.Pace())
            saver.save.assert_not_called()
            saver.forget.assert_not_called()
        self.assertEqual(self.keys(), ["number"] * 2)


class Programs(unittest.TestCase):
    def test_other_programs_do_not_get_the_key(self):
        with mock.patch.dict(os.environ, ANIWAFFLE_API_KEY="awp_secret", OTHER="x"):
            self.assertNotIn("ANIWAFFLE_API_KEY", av.child_environment())
            self.assertEqual(av.child_environment()["OTHER"], "x")
            with mock.patch.object(av.subprocess, "run", side_effect=av.subprocess.TimeoutExpired("ffmpeg", 1)) as run:
                with self.assertRaises(av.Stop):
                    av.encode(b"", ".wav", ".ogg")
            self.assertNotIn("awp_secret", str(run.call_args))
            self.assertIn("timeout", run.call_args.kwargs)


class Dialogue(unittest.TestCase):
    def test_menu_questions_stand_where_they_are_in_the_script(self):
        head, *rows = TAB.split("\n")
        lines = av.parse_dialogue("\n".join([head, *rows[:-1], rows[-1].replace("\t11\t", "\t4\t")]))
        self.assertEqual([line["id"] for line in lines], ["start_1", "", "start_2", "start_3", "start_4", "start_5"])


class Game(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name).resolve()
        (self.project / "game").mkdir()
        (self.project / "game/script.rpy").write_text(SCRIPT, encoding="utf-8")
        (self.project / av.CONFIG).write_text(
            av.CONFIG_TEMPLATE.format(voices="n = v1\nk = v2\nnarrator ="), encoding="utf-8")
        self.lines = av.parse_dialogue(TAB)
        self.state = {}

    def plan(self, pattern="voice/{id}.wav"):
        return av.plan(self.project, self.lines, av.read_config(self.project / av.CONFIG), pattern, self.state)

    def job(self, ident="start_1", pattern="voice/{id}.wav"):
        return next(job for job in self.plan(pattern) if job["id"] == ident)

    def sent(self, pattern="voice/{id}.wav"):
        return [job["id"] for job in self.plan(pattern) if job["state"] == av.SEND]

    def save(self, job, audio=b"ours"):
        saver = av.Saver(self.project, self.state)
        origin = {"recording": av.digest(job["source"].read_bytes())} if job["state"] == av.ADOPT else {"key": job["key"]}
        saver.save(job, audio, origin)
        saver.write_state()

    def tree(self):
        """Every file of the project and what is in it."""
        return {path.relative_to(self.project).as_posix(): path.read_bytes()
                for path in self.project.rglob("*") if path.is_file() and path.name != av.LOCK}


class Project(Game):
    def test_only_unvoiced_lines_are_sent(self):
        job = self.job()
        self.assertEqual((self.sent(), job["voice"], job["text"]),
                         (["start_1"], "v1", "<happy>こんにちは！ 元気？</happy>"))

    def test_all_shows_every_line_with_its_state(self):
        self.save(self.job())
        with contextlib.redirect_stdout(io.StringIO()) as out:
            av.show_plan(self.plan(), True)
        for shown in ("start_1  (voiced)  n: <happy>こんにちは！ 元気？</happy>", "start_2  (your recording)  k: ",
                      "start_3  (no voice)  narrator: ", "start_4  (variable)  n: ", "start_5  (no words)  n: ",
                      "game/script.rpy:11  (menu question)  narrator: はい"):
            self.assertIn(shown, out.getvalue())

    def test_only_changes_are_sent_again(self):
        self.save(self.job())
        self.assertEqual((self.sent(), self.job()["state"]), ([], av.VOICED))
        self.lines[0]["what"] = "さようなら"
        self.assertEqual(self.sent(), ["start_1"])

    def test_a_recording_is_never_replaced(self):
        job = self.job()
        self.save(job)
        job["path"].write_bytes(b"a human")
        self.lines[0]["what"] = "さようなら"
        self.assertEqual((self.sent(), self.job()["state"]), ([], av.RECORDED))

    def test_a_new_file_type_is_converted_not_bought(self):
        self.save(self.job())
        job = self.job(pattern="voice/{id}.ogg")
        self.assertEqual(job["state"], av.CONVERT)
        self.save(job, b"ogg")
        self.assertEqual(self.job(pattern="voice/{id}.ogg")["state"], av.VOICED)
        self.assertFalse(job["source"].exists())

    def test_a_recording_keeps_playing_after_a_new_file_type(self):
        self.save(self.job())
        recording = self.job()["path"]
        recording.write_bytes(b"a human")
        for pattern in ("voice/{id}.ogg", "voice/{id}.mp3"):
            job = self.job(pattern=pattern)
            self.assertEqual((self.sent(pattern), job["state"], job["source"]), ([], av.ADOPT, recording))
            self.save(job, b"a human, converted")
            self.assertEqual((self.sent(pattern), self.job(pattern=pattern)["state"]), ([], av.RECORDED))
        self.assertEqual(recording.read_bytes(), b"a human")
        # Back again, a newer take, and the original gone.
        self.assertEqual(self.job()["state"], av.RECORDED)
        recording.write_bytes(b"a better take")
        self.assertEqual(self.job(pattern=pattern)["state"], av.ADOPT)
        recording.unlink()
        self.assertEqual(self.job(pattern=pattern)["state"], av.RECORDED)

    def test_a_recording_added_next_to_a_generated_file_wins(self):
        self.save(self.job())
        for name in ("game/voice/start_1.mp3", "game/audio/voice/start_1.wav"):
            recording = self.project / name
            recording.parent.mkdir(parents=True, exist_ok=True)
            recording.write_bytes(b"a human")
            self.assertEqual((self.job()["state"], self.job()["source"]), (av.ADOPT, recording))
            recording.unlink()

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
    def test_file_types_convert_both_ways(self):
        with io.BytesIO() as buffer:
            with wave.open(buffer, "wb") as out:
                out.setnchannels(1)
                out.setsampwidth(2)
                out.setframerate(48000)
                out.writeframes(b"\1\2" * 4800)
            wav = buffer.getvalue()
        for suffix, start in {".ogg": b"OggS", ".opus": b"OggS", ".flac": b"fLaC", ".mp3": b"ID3"}.items():
            audio = av.encode(wav, ".wav", suffix)
            self.assertTrue(audio.startswith(start), suffix)
            self.assertTrue(av.encode(audio, suffix, ".wav").startswith(b"RIFF"), suffix)

    def test_auto_voice(self):
        self.assertEqual(av.setup_auto_voice(self.project), "voice/{id}.wav")
        self.assertEqual(av.setup_auto_voice(self.project), "voice/{id}.wav")
        self.assertIn("config.auto_voice", (self.project / av.SETUP).read_text())

    def test_the_games_own_auto_voice_is_kept(self):
        (self.project / "game/options.rpy").write_text('define config.auto_voice = "vo/{id}.ogg"\n')
        self.assertEqual(av.setup_auto_voice(self.project), "vo/{id}.ogg")
        self.assertNotIn("config.auto_voice", (self.project / av.SETUP).read_text())

    def test_new_characters_keep_the_users_notes(self):
        path = self.project / av.CONFIG
        before = path.read_bytes().replace(b"\n", b"\r\n") + b"# mine\r\n"
        path.write_bytes(before)
        backup = av.add_characters(path, ["m"])
        self.assertEqual(av.read_config(path)["voices"], {"m": "", "n": "v1", "k": "v2", "narrator": ""})
        self.assertEqual((backup.read_bytes(), path.read_bytes().replace(b"m =\r\n", b"", 1)), (before, before))
        nowhere = path.with_name(av.CONFIG + "-2.bak")   # a link to a file that is not there
        nowhere.symlink_to(self.project / "missing")
        self.assertNotIn(av.add_characters(path, ["o"]), (backup, nowhere))
        self.assertEqual((backup.read_bytes(), (self.project / "missing").exists()), (before, False))

    def test_an_account_problem_stops_and_keeps_finished_lines(self):
        lines = [dict(self.job(), id=f"l{i}", path=self.project / f"game/voice/l{i}.wav", text=str(i)) for i in range(20)]

        def answer(key, path, body, pace, limit, order):
            if body["text"] == "5":
                raise av.Refused(402, "402 insufficient_credit: empty")
            return b"\0\0"
        saver = av.Saver(self.project, self.state)
        with mock.patch.object(av, "request", answer), self.assertRaises(av.Stop):
            av.voice_lines("k", lines, saver)
        saver.write_state()
        saved = json.loads((self.project / av.STATE).read_text())
        self.assertEqual(set(saved), {p.stem for p in (self.project / "game/voice").glob("*.wav")})
        self.assertNotIn("l5", saved)

    # The user's own files come first.

    def test_a_file_added_during_the_run_stays(self):
        for name in ("voice/start_1.wav", "voice/start_1.mp3", "audio/voice/start_1.ogg"):
            with self.subTest(name):
                job = self.job()
                mine = self.project / "game" / name
                mine.parent.mkdir(parents=True, exist_ok=True)
                mine.write_bytes(b"a human")
                with self.assertRaises(av.Conflict) as conflict:
                    self.save(job)
                self.assertEqual((mine.read_bytes(), self.job()["state"] in (av.RECORDED, av.ADOPT)), (b"a human", True))
                self.assertEqual(conflict.exception.args[0].read_bytes(), b"ours")
                self.assertFalse(conflict.exception.args[0].is_relative_to(self.project / "game"))
                mine.unlink()

    def test_a_generated_file_replaced_during_the_run_stays(self):
        self.save(self.job())
        for pattern in ("voice/{id}.wav", "voice/{id}.ogg"):   # sent again, and converted
            self.lines[0]["what"] = "さようなら" if pattern.endswith("wav") else "こんにちは！{w} 元気？"
            job = self.job(pattern=pattern)
            self.assertEqual(job["state"], av.SEND if pattern.endswith("wav") else av.CONVERT)
            job["made"].write_bytes(b"a human")
            with self.assertRaises(av.Conflict):
                self.save(job, b"new")
            self.assertEqual(job["made"].read_bytes(), b"a human")
            self.assertFalse((self.project / "game/voice/start_1.ogg").exists())
            job["made"].write_bytes(b"ours")

    def test_a_file_that_comes_at_the_last_moment_stays(self):
        job, create = self.job(), av.create

        def late(temporary, path):
            if path == job["path"]:
                path.write_bytes(b"a human")
            create(temporary, path)
        with mock.patch.object(av, "create", late), self.assertRaises(av.Conflict):
            self.save(job)
        self.assertEqual((job["path"].read_bytes(), self.job()["state"]), (b"a human", av.RECORDED))
        self.assertEqual(list(job["path"].parent.iterdir()), [job["path"]])   # no temporary file is left

    def test_a_recording_put_over_our_file_while_it_is_replaced_stays(self):
        self.save(self.job())
        self.lines[0]["what"] = "さようなら"
        job, saver = self.job(), av.Saver(self.project, self.state)
        write_state = saver.write_state

        def late():   # after the first look at the file, and before the new one takes its place
            job["path"].write_bytes(b"a human")
            write_state()
        with mock.patch.object(saver, "write_state", late), self.assertRaises(av.Conflict) as conflict:
            saver.save(job, b"new", {"key": job["key"]})
        self.assertEqual((job["path"].read_bytes(), conflict.exception.args[0].read_bytes()), (b"a human", b"new"))
        self.assertEqual(self.job()["state"], av.RECORDED)

    def test_a_folder_that_became_a_link_is_not_followed_out_of_the_game(self):
        job, outside = self.job(), self.project / "outside"
        outside.mkdir()
        (self.project / "game/voice").symlink_to(outside)
        with self.assertRaises(av.Stop):
            self.save(job)
        self.assertEqual(list(outside.iterdir()), [])

    def test_a_disk_without_hard_links_is_as_safe(self):
        with mock.patch.object(av.os, "link", side_effect=OSError):
            self.save(self.job())
            self.assertEqual(self.job()["state"], av.VOICED)
            temporary = av.write_temporary(self.job()["path"], b"x")
            with self.assertRaises(FileExistsError):
                av.create(temporary, self.job()["path"])
        self.assertEqual(self.job()["path"].read_bytes(), b"ours")

    @unittest.skipUnless(hasattr(os, "fork"), "needs fork")
    def test_a_run_that_is_killed_at_any_step_leaves_audio_that_is_known(self):
        """Ends the process before every single change on the disk, for a new, a changed and a converted line."""
        steps = ("replace", "link", "unlink", "rename", "fsync")
        for before, what, pattern in ((None, "あ", "voice/{id}.wav"), (b"old", "い", "voice/{id}.wav"),
                                      (b"old", "あ", "voice/{id}.ogg")):
            for count in range(30):
                shutil.rmtree(self.project / "game/voice", ignore_errors=True)
                (self.project / av.STATE).unlink(missing_ok=True)
                self.state, self.lines[0]["what"] = {}, "あ"
                if before:
                    self.save(self.job(), before)
                self.lines[0]["what"] = what
                child = os.fork()
                if not child:
                    left = [count]
                    for name in steps:
                        def step(*args, real=getattr(os, name), **more):
                            left[0] -= 1
                            if left[0] < 0:
                                os._exit(9)
                            return real(*args, **more)
                        setattr(os, name, step)
                    self.save(self.job(pattern=pattern), b"new")
                    os._exit(0)
                done = os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]) == 0
                self.state = av.read_state(self.project)
                job = self.job(pattern=pattern)
                audio = job["made"] and job["made"].read_bytes()
                self.assertIn(job["state"], (av.SEND, av.VOICED, av.CONVERT), (before, count))
                self.assertIn(audio, (before, b"new"), (before, count))
                self.assertEqual(job["state"] == av.VOICED, audio == b"new", (before, count))
                saver = av.Saver(self.project, self.state)
                saver.tidy()
                left_over = {p.name for p in (self.project / "game/voice").glob("[!.]*")}
                self.assertEqual(left_over, {job["made"].name} if audio else set(), (before, count))
                if done:
                    break
            self.assertTrue(done)
            self.assertGreater(count, 4)

    def test_nothing_outside_the_game_folder_is_touched(self):
        for pattern in ("../other/{id}.wav", "/tmp/{id}.wav", "voice/../../{id}.wav"):
            with self.assertRaises(av.Stop):
                self.plan(pattern)
        outside = self.project / "outside"
        outside.mkdir()
        (self.project / "game/link").symlink_to(outside)
        with self.assertRaises(av.Stop):
            self.plan("link/{id}.wav")
        self.state["start_1"] = {"key": "k", "file": "f", "path": "../aniwaffle.ini"}
        with self.assertRaises(av.Stop):
            self.plan()

    def test_a_damaged_state_file_stops_the_run(self):
        for broken in ("", "[]", '{"a": 1}', '{"a": {"key": "k"}}'):
            (self.project / av.STATE).write_text(broken)
            with self.assertRaises(av.Stop):
                av.read_state(self.project)


class Command(Game):
    """The whole command, with a stand-in for Ren'Py's export and for the network."""

    def setUp(self):
        super().setUp()
        self.sent_texts, self.numbers, self.failure = [], [], None

    def request(self, key, path, body=None, pace=None, limit=0, order=None):
        if path == "/voices":
            return json.dumps({"voices": [{"id": v, "name": v, "commercial_use": "prohibited"} for v in ("v1", "v2")]}).encode()
        self.sent_texts.append(body["text"])
        self.assertIn(order, json.loads((self.project / av.ORDERS).read_text()).values())   # on the disk before it is sent
        self.numbers.append(order)
        if self.failure is not None:
            raise av.Refused(self.failure, "no answer")
        return b"\1\2" * 100

    def command(self, *options, answer=None):
        out = io.StringIO()
        with mock.patch.object(av, "export_dialogue", lambda *_: av.parse_dialogue(TAB)), \
                mock.patch.object(av, "find_sdk", lambda _: None), mock.patch.object(av, "request", self.request), \
                mock.patch.dict(os.environ, ANIWAFFLE_API_KEY="awp_x"), \
                mock.patch.object(sys, "argv", ["x", str(self.project), *options]), \
                mock.patch.object(sys, "stdin", mock.Mock(isatty=lambda: answer is not None)), \
                mock.patch("builtins.input", lambda _: answer), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            out.reconfigure = lambda **_: None
            self.code = av.main()
        return out.getvalue()

    def set_voice(self, name, voice):
        path = self.project / av.CONFIG
        path.write_text("\n".join(f"{name} = {voice}" if line.startswith(f"{name} =") else line
                                  for line in path.read_text().split("\n")))

    def test_a_dry_run_writes_nothing(self):
        for prepare in (lambda: None, lambda: (self.project / av.CONFIG).unlink(),
                        lambda: (self.project / av.CONFIG).write_text("[voices]\nn = v1\n")):
            prepare()
            before = self.tree()
            self.command("--dry-run", "--all")
            self.assertEqual((self.code, self.tree()), (0, before))

    def test_a_switched_off_line_goes_silent_after_a_yes(self):
        self.command("--yes")
        voice = self.project / "game/voice/start_1.wav"
        audio = voice.read_bytes()
        self.set_voice("n", "")
        self.set_voice("k", "")
        self.assertIn("still plays them: start_1", self.command("--dry-run"))
        self.command(answer="n")
        self.command()   # no terminal, no --yes
        self.assertTrue(voice.exists())
        self.command(answer="y")
        self.assertFalse(voice.exists())
        off = self.project / av.OFF / "voice/start_1.wav"
        self.assertEqual(off.read_bytes(), audio)
        # Moved back by hand and switched on again, it is known and costs nothing.
        off.rename(voice)
        self.set_voice("n", "v1")
        self.sent_texts.clear()
        self.assertIn("Already voiced: 1", self.command("--yes"))
        self.assertEqual(self.sent_texts, [])

    def test_the_next_run_goes_on_with_the_same_order(self):
        def run(failure):
            self.failure = failure
            self.numbers.clear()
            self.command("--yes")
            return set(self.numbers)

        self.set_voice("k", "")
        for failure in (0, 429, 402, 503):   # a refusal says nothing about an earlier try whose answer was lost
            lost = run(failure)
            self.assertEqual(len(lost), 1)
            self.assertEqual(run(None), lost)
            self.assertFalse((self.project / av.ORDERS).exists())
            self.assertEqual(run(None), set())
            (self.project / "game/voice/start_1.wav").unlink()   # the user wants another take
            self.assertNotEqual(run(410), lost)
        gone = run(410)
        self.assertNotEqual(run(None), gone)

    def test_a_second_command_for_the_same_game_does_nothing(self):
        with av.only_run(self.project):
            for option in ("--yes", "--dry-run"):
                self.assertIn("already working on this game", self.command(option))
                self.assertEqual((self.code, self.sent_texts), (1, []))
        write_state, writes = av.Saver.write_state, []

        def locked(saver):   # still, at every write up to the last one
            with self.assertRaises(av.Stop), av.only_run(self.project):
                pass
            writes.append(1)
            write_state(saver)
        with mock.patch.object(av.Saver, "write_state", locked):
            self.command("--yes")
        self.assertEqual((self.code, len(self.sent_texts), len(writes)), (0, 1, 2))

    def test_a_damaged_list_of_orders_stops_the_run(self):
        (self.project / av.ORDERS).write_text("[1")
        self.assertIn("is damaged", self.command("--yes"))
        self.assertEqual(self.sent_texts, [])

    def test_a_recording_of_a_switched_off_line_stays(self):
        self.command("--yes")
        voice = self.project / "game/voice/start_1.wav"
        voice.write_bytes(b"a human")
        self.set_voice("n", "")
        self.command("--yes")
        self.assertEqual(voice.read_bytes(), b"a human")

    def test_only_our_own_unused_files_are_named(self):
        self.command("--yes")
        path = self.project / av.STATE
        state = json.loads(path.read_text())
        path.write_text(json.dumps({"gone_1": state["start_1"]}))
        self.assertIn("no line uses them any more: voice/start_1.wav", self.command("--dry-run"))
        (self.project / "game/voice/start_1.wav").write_bytes(b"a human")
        self.assertNotIn("start_1.wav", self.command("--dry-run"))

    def test_the_free_note_is_always_shown(self):
        shown = self.command("--yes")
        self.assertIn(av.FREE_NOTE, shown)
        self.assertIn("Not for commercial use: v1.", shown)

    def test_every_line_whose_audio_is_gone_is_named_before_its_number_goes(self):
        first = av.parse_dialogue(TAB)[0]
        jobs = [dict(first, id=f"l{i}", text=str(i), voice="v1", model="m", key="k", state=av.SEND,
                     path=self.project / f"game/voice/l{i}.wav") for i in range(5)]
        for stops in (False, True):   # also when another line ends the run first
            with self.subTest(stops=stops):
                shutil.rmtree(self.project / "game/voice", ignore_errors=True)
                saver, out = av.Saver(self.project, {}), io.StringIO()

                def answer(key, path, body, pace, limit, order):
                    if body["text"] == "0" and stops:
                        raise av.Refused(402, "402 empty")
                    if body["text"] in "12":
                        if stops:
                            pace.end.wait(5)
                        raise av.Refused(410, "410 gone")
                    return b"\0\0"
                forget = saver.forget

                def told(name):
                    self.assertIn("may already have been charged: l1, l2.", out.getvalue())
                    forget(name)
                with mock.patch.object(av, "request", answer), contextlib.redirect_stdout(out):
                    if stops:
                        with mock.patch.object(saver, "forget", told), self.assertRaises(av.Stop):
                            av.voice_lines("k", jobs[:3], saver)
                    else:
                        self.assertEqual(av.voice_lines("k", jobs, saver), 2)
                        self.assertEqual(len(list((self.project / "game/voice").glob("*.wav"))), 3)
                self.assertIn("may already have been charged: l1, l2.", out.getvalue())
                self.assertEqual(len(saver.orders), int(stops))   # the refused line keeps its number


class Export(Game):
    def export(self, run):
        with mock.patch.object(av, "sdk_python", lambda _: "python"), mock.patch.object(av.subprocess, "run", run):
            return av.export_dialogue(Path("sdk"), self.project)

    def test_the_users_dialogue_tab_survives(self):
        tab = self.project / "dialogue.tab"

        def good(*_, **__):
            tab.write_text(TAB, encoding="utf-8")
            return mock.Mock(returncode=0, stdout="")

        def killed(*_, **__):
            tab.write_text("half")
            self.on_disk = self.tree()
            raise KeyboardInterrupt
        self.assertEqual(len(self.export(good)), 6)
        self.assertFalse(tab.exists())
        tab.write_text("mine")
        self.export(good)
        self.assertEqual(tab.read_text(), "mine")
        with self.assertRaises(KeyboardInterrupt):
            self.export(killed)
        self.assertEqual(tab.read_text(), "mine")
        with self.assertRaises(av.Stop):   # Ren'Py wrote a file and failed.
            self.export(lambda *_, **__: (tab.write_text("half"), mock.Mock(returncode=1, stdout=""))[1])
        self.assertEqual(tab.read_text(), "mine")
        # With no chance to clean up, the file is still on the disk, and the next run does not write over it.
        self.assertEqual(self.on_disk["dialogue.tab.aniwaffle-kept"], b"mine")
        (self.project / "dialogue.tab.aniwaffle-kept").write_text("mine")
        tab.write_text("half")
        with self.assertRaises(av.Stop):
            self.export(good)
        tab.unlink()
        self.export(good)
        self.assertEqual(tab.read_text(), "mine")


if __name__ == "__main__":
    unittest.main()

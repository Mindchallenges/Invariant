"""core/kills: which shell commands signal processes picked by name (ADR-042 D13).

Every command here is a string read by a pure function. Nothing is run,
listed or signalled.
"""

from __future__ import annotations

import pytest

from invariant.core.kills import WideKill, machine_wide

#: Each signals processes picked by name, by command line, or all of them.
REFUSED = [
    # by name or command line, plain
    "pkill node",
    "pkill -f server",
    "pkill -9 -f 'next dev'",
    "pkill -KILL node",
    "pkill --signal TERM node",
    "pkill --signal=9 --full node",
    "pkill -x claude",
    "pkill -n node",
    "pkill -If node",
    # by user, group or terminal alone
    "pkill -u me",
    "pkill -U501",
    "pkill -t ttys003",
    "pkill --euid me",
    # the incident: BSD reads what follows the first pattern as patterns
    "pkill -f 'cat$' -U 501",
    "pkill -f x -P 123",
    "pkill x -F /tmp/x.pid",
    "pkill -- -P 123",
    # a bound that bounds nothing
    "pkill -v -P 123",
    "pkill --inverse -P 123 node",
    "pkill -P 1",
    "pkill -P 123,1 node",
    "pkill -P 0 node",
    "pkill -P $(pgrep -f server)",
    # killall
    "killall node",
    "killall -9 node",
    "killall -SIGKILL node",
    "killall -m 'no.*'",
    "killall -u me",
    "killall -c node",
    "killall -v -- node",
    "killall -s KILL node",
    "killall -s 9 node",
    "killall -s SIGHUP node",
    "killall --signal KILL node",
    "killall --user me",
    "killall node -s",
    # the same pick in two steps
    "kill $(pgrep -f server)",
    "kill -9 `pgrep node`",
    'kill -9 "$(pgrep -f "next dev")"',
    "kill $(pidof node)",
    "kill $(ps aux | grep node | awk '{print $2}')",
    "kill $(pgrep -P $(pgrep node))",
    "kill $(command pgrep node | head -1)",
    "pgrep -f server | xargs kill",
    "pgrep -f server | xargs -r kill -9",
    "pgrep -f server | xargs -n 1 kill",
    "pgrep -f server | xargs -I{} kill -9 {}",
    "pgrep -f server |\n  xargs kill",
    "pgrep node | grep -v 12 | xargs kill",
    "ps aux | grep server | grep -v grep | awk '{print $2}' | xargs kill -9",
    "(pgrep node) | xargs kill",
    "pgrep node | xargs pkill -P",
    "echo node | xargs pkill",
    "echo node | xargs killall",
    # every process there is
    "kill -9 -1",
    "kill -- -1",
    "kill -s KILL -1",
    "kill -1 -1",
    "kill -TERM -- -1",
    # behind something
    "/usr/bin/pkill node",
    "\\pkill node",
    "'pkill' node",
    "FOO=1 pkill node",
    "FOO=1 BAR='a b' pkill node",
    "env pkill node",
    "env -i -u HOME FOO=1 pkill node",
    "command pkill node",
    "command -p pkill node",
    "builtin command pkill node",
    "exec pkill node",
    "exec -a x pkill node",
    "sudo pkill node",
    "sudo -u root -n /usr/bin/pkill node",
    "doas pkill node",
    "nohup pkill node &",
    "nice -n 10 pkill node",
    "time pkill node",
    "time -p pkill node",
    "timeout -k 5 10 pkill node",
    "setsid pkill node",
    "stdbuf -o L pkill node",
    "caffeinate -t 5 pkill node",
    "sudo env FOO=1 nohup pkill node",
    # anywhere in the line
    "npm test; pkill node",
    "npm test && pkill node",
    "npm test || pkill node",
    "npm test & pkill node",
    "npm test\npkill node",
    "npm test # don't stop\npkill node",
    "echo node | pkill -f x",
    "(cd x && pkill node)",
    "{ pkill node; }",
    "if true; then pkill node; fi",
    "while true; do pkill node; done",
    "! pkill node",
    "x=$(pkill node)",
    'echo "$(pkill node)"',
    'echo "`pkill node`"',
    "pkill \\\n  -f server",
    "pkill node 2>/dev/null || true",
    "2>/dev/null pkill node",
    "pkill node >/dev/null 2>&1",
    "cat <<'EOF' > note.txt\nit's text\nEOF\npkill node",
    # inside a script given as text
    "sh -c 'pkill node'",
    "bash -lc 'npm test; pkill node'",
    "bash -o pipefail -c 'pkill node'",
    "/bin/zsh -c \"pkill node\"",
    "sudo sh -c 'pkill node'",
    "sh -c \"sh -c 'pkill node'\"",
    "eval 'pkill node'",
    "eval pkill node",
    "trap 'pkill node' EXIT",
    "sh -c 'kill $(pgrep node)'",
]

#: Each signals nothing, names its processes by number, or only says the words.
ALLOWED = [
    # only lists
    "pgrep -f server",
    "pgrep -fl server | head",
    "pidof node",
    "ps aux | grep node",
    "killall -l",
    "killall -s node",
    "killall -d node",
    "killall -vs node",
    "killall -9 -s node",
    "killall --list",
    "killall -help",
    "killall --version",
    "kill -l",
    "kill -L",
    "pkill --help",
    "pkill -V",
    "pkill",
    "killall",
    "pkill -f",
    # signal 0
    "pkill -0 node",
    "pkill --signal 0 node",
    "killall -0 node",
    "killall -s 0 node",
    "kill -0 $(pgrep node)",
    "kill -s 0 $(pgrep node)",
    # one's own, by pid
    "kill 123",
    "kill -9 123 456",
    "kill -1 123",
    "kill -s TERM 123",
    "kill -- -123",
    "kill %1",
    "kill $!",
    "kill \"$pid\"",
    "kill \"$(cat server.pid)\"",
    "cat server.pid | xargs kill",
    "lsof -ti tcp:3000 | xargs kill",
    "jobs -p | xargs kill",
    "npm run dev & echo $! > server.pid",
    # genuinely bounded
    "pkill -P 123",
    "pkill -P123",
    "pkill -P $$",
    "pkill -9 -P 123 node",
    "pkill -fP 123 node",
    "pkill --parent 123 -f node",
    "pkill --parent=123 node",
    "pkill -F server.pid",
    "pkill -g 0 node",
    "pkill -s 0 node",
    "cat server.pid | xargs pkill -P",
    "kill $(pgrep -P 123)",
    "pgrep -P 123 | xargs kill",
    "kill $(ps -o pid= -p 123)",
    "kill $(ps -o pid= --ppid 123)",
    # a list that feeds no kill
    "pgrep node; kill 123",
    "pgrep node | wc -l; cat server.pid | xargs kill",
    "pgrep node | xargs ps -p",
    "pgrep node | kill 123",
    "echo $(pgrep node); kill 123",
    # words, not commands
    "echo pkill node",
    "echo 'pkill node; killall node'",
    "echo '$(pkill node)'",
    "echo \\$(true) '`pkill node`'",
    "grep -rn 'pkill -f' src",
    "rg \"pkill|killall\" src",
    "git commit -m 'Refuse pkill -f; killall too'",
    "git commit -m \"Refuse\npkill -f server\"",
    "git log --grep pkill",
    "man pkill",
    "which pkill killall",
    "command -v pkill",
    "command -V killall",
    "type pkill",
    "echo hi # pkill node",
    "# pkill node\necho hi",
    "echo a#b",
    "echo hi > pkill",
    "cat < killall",
    "cat <<'EOF'\npkill node\nEOF",
    "cat <<EOF > f\npkill node\nEOF\necho done",
    "cat <<-EOF\n\tpkill node\n\tEOF\necho done",
    "cat <<\"EOF\"\ndon't\npkill node\nEOF",
    "cat <<A <<B\npkill node\nA\nkillall node\nB\necho done",
    "git commit -m \"$(cat <<'EOF'\nRefuse \"a kill\npkill node\nit's here\nEOF\n)\"",
    "cat <<< 'pkill node'",
    # not seen, and said so in the record
    "sh ./stop.sh",
    "bash stop.sh -c pkill",
    "make stop",
    "python -c 'import os; os.system(\"pkill node\")'",
    "ssh host 'pkill node'",
    "docker exec box pkill node",
    "pids=$(pgrep node); kill $pids",
    "sh <<'EOF'\npkill node\nEOF",
    "trap - EXIT",
    "trap",
    "eval",
    "sh -c",
    "env",
    "sudo -l",
    "xargs",
    "",
    "   ",
    "echo 'open",
]


@pytest.mark.parametrize("command", REFUSED)
def test_a_kill_by_name_or_command_line_is_found(command):
    assert isinstance(machine_wide(command), WideKill), command


@pytest.mark.parametrize("command", ALLOWED)
def test_everything_else_is_left_alone(command):
    assert machine_wide(command) is None, command


class TestWhatItSays:
    def test_the_incident_names_every_pattern_and_the_misread_option(self):
        hit = machine_wide("pkill -f 'cat$' -U 501")
        assert hit.command == "pkill -f 'cat$' -U 501"
        assert hit.reach == (
            "every process on this machine whose whole command line matches "
            "'cat$', '-U' or '501'"
        )
        assert "'-U'" in hit.note and "pattern" in hit.note

    def test_a_name_is_said_to_be_a_name(self):
        hit = machine_wide("npm test; sudo pkill node")
        assert hit.command == "pkill node"
        assert hit.reach == "every process on this machine whose name matches 'node'"
        assert hit.note == ""

    def test_an_inverted_pick(self):
        assert machine_wide("pkill -v -P 123").reach == (
            "every process on this machine but those it names")

    def test_a_pick_with_no_pattern(self):
        assert machine_wide("pkill -u me").reach == (
            "every process on this machine of the user, group, terminal or parent it names")

    def test_killall(self):
        assert machine_wide("killall -9 node vite").reach == (
            "every process on this machine named 'node' or 'vite'")
        assert machine_wide("killall -u me").reach == (
            "every process on this machine of the user or terminal it names")

    def test_a_kill_fed_by_a_listing_names_the_listing(self):
        assert machine_wide("kill $(pgrep -f server)").reach == (
            "every process on this machine whose whole command line matches 'server', "
            "listed by pgrep")
        assert machine_wide("pidof node | xargs kill").reach == (
            "every process on this machine named 'node', listed by pidof")
        assert machine_wide("ps aux | grep x | xargs kill").reach == (
            "every process a filter picks from the whole machine's, listed by ps")

    def test_a_name_read_from_the_pipe(self):
        hit = machine_wide("echo node | xargs pkill")
        assert hit.command == "pkill"
        assert "read from the pipe" in hit.reach

    def test_every_process(self):
        assert machine_wide("kill -9 -1").reach == "every process this user may signal"

    def test_many_patterns_and_long_commands_are_cut(self):
        hit = machine_wide("pkill a b c d e f " + "x" * 300)
        assert "'a', 'b', 'c', 'd' and 3 more" in hit.reach
        assert len(hit.command) <= 120 and hit.command.endswith("...")

    def test_a_script_nested_past_the_bound_is_not_read(self):
        command = "pkill node"
        for _ in range(40):
            command = f"$({command})"
        assert machine_wide("echo " + command) is None

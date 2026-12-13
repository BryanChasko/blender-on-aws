"""unit tests for stop-idle-box. no aws calls: boto3 is replaced by a stub before app is imported."""
import sys
from types import SimpleNamespace
from unittest import mock

import pytest

sys.modules["boto3"] = mock.MagicMock()

import app  # noqa: E402  (import after the stub)


class FakeNotFound(Exception):
    pass


class FakeSsm:
    def __init__(self, invocations):
        self.invocations = list(invocations)
        self.exceptions = SimpleNamespace(InvocationDoesNotExist=FakeNotFound)
        self.sent = []

    def send_command(self, **kwargs):
        self.sent.append(kwargs)
        return {"Command": {"CommandId": "cmd-1"}}

    def get_command_invocation(self, CommandId, InstanceId):
        item = self.invocations.pop(0)
        if item is None:
            raise FakeNotFound()
        return item


class FakeEc2:
    def __init__(self, state="running"):
        self.state = state
        self.stopped = []

    def describe_instances(self, InstanceIds):
        return {"Reservations": [{"Instances": [{"State": {"Name": self.state}}]}]}

    def stop_instances(self, InstanceIds):
        self.stopped.append(list(InstanceIds))


@pytest.mark.parametrize(
    "status, stdout, expected_stop",
    [
        ("Success", "blender=idle\ngpu=0\n", True),
        ("Success", "blender=running\ngpu=0\n", False),
        ("Success", "blender=idle\ngpu=37\n", False),
        ("Success", "blender=idle\ngpu=\n", False),
        ("Success", "gpu=0\n", False),
        ("Success", "", False),
        ("Failed", "blender=idle\ngpu=0\n", False),
        ("TimedOut", "blender=idle\ngpu=0\n", False),
        ("Pending", "blender=idle\ngpu=0\n", False),
    ],
)
def test_decide_stops_only_when_idle_and_gpu_zero(status, stdout, expected_stop):
    stop, reason = app.decide(status, stdout)
    assert stop is expected_stop
    assert reason


def test_shell_command_does_not_match_its_own_shell():
    # the pattern "[b]lender -b" must not match the literal command text, or the ssm shell looks busy forever.
    import re

    assert re.search(r"[b]lender -b", app.SHELL_COMMAND) is None
    assert re.search(r"[b]lender -b", "/opt/blender-5.2.5/blender -b --factory-startup") is not None


def test_handler_stops_idle_running_box(monkeypatch):
    monkeypatch.setenv("INSTANCE_ID", "i-0123456789abcdef0")
    fake_ssm = FakeSsm([{"Status": "Success", "StandardOutputContent": "blender=idle\ngpu=0\n"}])
    fake_ec2 = FakeEc2("running")
    monkeypatch.setattr(app, "ssm", fake_ssm)
    monkeypatch.setattr(app, "ec2", fake_ec2)
    monkeypatch.setattr(app.time, "sleep", lambda s: None)

    result = app.handler({}, None)

    assert result["action"] == "stopped"
    assert fake_ec2.stopped == [["i-0123456789abcdef0"]]
    sent = fake_ssm.sent[0]
    assert sent["DocumentName"] == "AWS-RunShellScript"
    assert sent["InstanceIds"] == ["i-0123456789abcdef0"]


def test_handler_keeps_busy_box_and_waits_through_pending(monkeypatch):
    monkeypatch.setenv("INSTANCE_ID", "i-0123456789abcdef0")
    fake_ssm = FakeSsm(
        [
            None,
            {"Status": "InProgress", "StandardOutputContent": ""},
            {"Status": "Success", "StandardOutputContent": "blender=running\ngpu=80\n"},
        ]
    )
    fake_ec2 = FakeEc2("running")
    monkeypatch.setattr(app, "ssm", fake_ssm)
    monkeypatch.setattr(app, "ec2", fake_ec2)
    monkeypatch.setattr(app.time, "sleep", lambda s: None)

    result = app.handler({}, None)

    assert result["action"] == "none"
    assert fake_ec2.stopped == []


def test_handler_does_not_check_a_stopped_box(monkeypatch):
    monkeypatch.setenv("INSTANCE_ID", "i-0123456789abcdef0")
    fake_ssm = FakeSsm([])
    fake_ec2 = FakeEc2("stopped")
    monkeypatch.setattr(app, "ssm", fake_ssm)
    monkeypatch.setattr(app, "ec2", fake_ec2)

    result = app.handler({}, None)

    assert result["action"] == "none"
    assert fake_ssm.sent == []
    assert fake_ec2.stopped == []

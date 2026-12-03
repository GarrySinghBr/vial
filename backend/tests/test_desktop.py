"""The desktop launcher's pieces that don't need a window."""

from __future__ import annotations

import socket

from vial_server.desktop import InstanceLock, free_port


def test_free_port_is_bindable():
    port = free_port()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", port))


def test_only_one_instance_per_data_folder(tmp_path):
    first = InstanceLock(tmp_path / "desktop.lock")
    second = InstanceLock(tmp_path / "desktop.lock")
    assert first.acquire()
    assert not second.acquire()
    first.release()
    assert second.acquire()
    second.release()

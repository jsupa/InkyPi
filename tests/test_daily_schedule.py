import json
from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest
import pytz
from flask import Flask

from blueprints.playlist import playlist_bp
from blueprints.plugin import plugin_bp
from model import Playlist, PlaylistManager, PluginInstance, RefreshInfo
from refresh_task import RefreshTask
from utils.time_utils import parse_refresh_settings


SLOTS = ["07:30", "16:30", "22:30"]
ZONE = pytz.timezone("Europe/Bratislava")


def local(time):
    return ZONE.localize(datetime.fromisoformat("2026-12-28T" + time))


def make_task(latest=None):
    manager = PlaylistManager([Playlist("Default", "00:00", "24:00")])
    plugin = PluginInstance("ezaltz", "EZALTZ", {}, {"scheduled": SLOTS}, latest)
    manager.playlists[0].plugins.append(plugin)
    config = Mock()
    config.get_config.return_value = 3600
    config.get_playlist_manager.return_value = manager
    info = RefreshInfo("Playlist", "ezaltz", latest, None, "Default", "EZALTZ")
    config.get_refresh_info.return_value = info
    return RefreshTask(config, Mock()), manager, info, plugin


def test_daily_schedule_with_hourly_playlist_cycle():
    task, manager, info, plugin = make_task("2026-12-27T22:30:09+01:00")
    fired = []
    for minute in range(24 * 60):
        now = local("00:00") + timedelta(minutes=minute)
        _, selected = task._determine_next_plugin(manager, info, now)
        if selected:
            fired.append(now.strftime("%H:%M"))
            assert selected is plugin
            info.refresh_time = plugin.latest_refresh_time = now.isoformat()
    assert fired == SLOTS


def test_slot_interrupts_cycle_and_clock_aligns_after_render():
    task, manager, info, plugin = make_task(local("07:27").isoformat())
    task._get_current_datetime = lambda: local("07:29:42.500")
    assert task._wait_seconds() == 17.5
    assert task._determine_next_plugin(manager, info, local("07:30"))[1] is plugin
    plugin.latest_refresh_time = local("07:30").isoformat()
    assert not plugin.should_refresh(local("07:30:45"))
    assert not plugin.should_refresh(local("16:29:59"))
    assert plugin.should_refresh(local("16:32"))


def test_new_schedule_and_mixed_playlist():
    task, manager, info, plugin = make_task()
    assert task._determine_next_plugin(manager, info, local("07:29")) == (None, None)
    other = PluginInstance("clock", "Clock", {}, {"interval": 3600})
    manager.playlists[0].plugins.append(other)
    assert task._determine_next_plugin(manager, info, local("07:29"))[1] is other
    info.refresh_time = local("07:29").isoformat()
    assert task._determine_next_plugin(manager, info, local("07:30"))[1] is plugin


def test_repeated_hour_and_midnight():
    plugin = PluginInstance("clock", "Clock", {}, {"scheduled": ["00:00", "02:30"]},
                            "2026-10-25T02:30:00+02:00")
    repeated = ZONE.localize(datetime(2026, 10, 25, 2, 30), is_dst=False)
    assert not plugin.should_refresh(repeated)
    assert plugin.should_refresh(ZONE.localize(datetime(2026, 10, 26, 0, 0)))


def test_single_time_and_interval_compatibility():
    task, manager, info, plugin = make_task(local("06:30").isoformat())
    plugin.refresh = parse_refresh_settings({"refreshType": "scheduled", "refreshTime": "09:15"})
    assert plugin.refresh == {"scheduled": "09:15"}
    assert not plugin.should_refresh(local("09:14"))
    assert plugin.should_refresh(local("09:15"))
    plugin.refresh = parse_refresh_settings({"refreshType": "interval", "interval": "3", "unit": "hour"})
    assert task._wait_seconds() == 3600
    assert not plugin.should_refresh(local("09:29"))
    assert plugin.should_refresh(local("09:30"))


@pytest.mark.parametrize("times", [[], [""], [None], ["24:00"], ["12:60"], ["7:30"], ["08:00", "08:00"]])
def test_invalid_times(times):
    with pytest.raises(ValueError):
        parse_refresh_settings({"refreshType": "scheduled", "refreshTimes": times})


def test_create_edit_and_persist_schedule():
    task, manager, _, _ = make_task()
    app = Flask(__name__)
    app.register_blueprint(playlist_bp)
    app.register_blueprint(plugin_bp)
    app.config.update(DEVICE_CONFIG=task.device_config, REFRESH_TASK=Mock())
    client = app.test_client()
    settings = {"playlist": "Default", "instance_name": "Second", "refreshType": "scheduled",
                "refreshTimes": list(reversed(SLOTS))}
    form = {"plugin_id": "ezaltz", "refresh_settings": json.dumps(settings), "example": "preserved"}
    assert client.post("/add_plugin", data=form).status_code == 200
    restored = PlaylistManager.from_dict(json.loads(json.dumps(manager.to_dict())))
    assert restored.find_plugin("ezaltz", "Second").refresh == {"scheduled": SLOTS}
    form.pop("example")
    url = "/update_plugin_instance/Second"
    settings["refreshTimes"] = ["12:99"]
    form["refresh_settings"] = json.dumps(settings)
    assert client.put(url, data=form).status_code == 400
    plugin = manager.find_plugin("ezaltz", "Second")
    assert plugin.refresh == {"scheduled": SLOTS}
    settings["refreshTimes"] = ["06:05", "17:32"]
    form["refresh_settings"] = json.dumps(settings)
    assert client.put(url, data=form).status_code == 200
    assert plugin.refresh == {"scheduled": settings["refreshTimes"]}
    assert plugin.settings == {"example": "preserved"}
    assert app.config["REFRESH_TASK"].signal_config_change.call_count == 2

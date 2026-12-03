from __future__ import annotations


def list_input_devices(sd_module):
    devices = sd_module.query_devices()
    items = []
    for index, dev in enumerate(devices):
        if dev["max_input_channels"] > 0:
            items.append((index, f"{index} - {dev['name']}"))
    return items


def build_recording_callback(chunk_list, meter_cb=None):
    def callback(indata, frames, time_info, status):
        if meter_cb is not None:
            try:
                meter_cb(indata)
            except Exception:
                pass
        if status:
            pass
        chunk_list.append(indata.copy())

    return callback

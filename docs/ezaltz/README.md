# EZALTZ monthly sales display

The plugin reads aggregate sales from the EZALTZ stats API using a read-only display token stored in `/etc/inkypi/ezaltz.token`. Keep that file readable only by the service account. Restart InkyPi after installing the plugin, then add EZALTZ to a playlist. Open **Playlists**, select the clock next to EZALTZ and choose **Daily at**. Use **+ Add time** for each additional refresh, for example 07:30, 16:30 and 22:30. Save the settings. Times follow the device time zone in Settings.

Scheduled refreshes take priority over the playlist cycle while the playlist is active. The cycle can still rotate cached images in a multi-plugin playlist. Use **Every** to switch back to interval refreshes.

The dashboard uses UTC sales periods, Monday-start weeks and Bratislava timestamps. The small weekly comparison uses the same elapsed period last week. The primary comparisons use the full previous day, week and month. Totals include all channels. The revenue table shows only Reborn and Instant.

Run `python3 docs/ezaltz/preview.py` and open [the offline preview](index.html) to review synthetic numbers without a device.

![Landscape preview](800x480.png)

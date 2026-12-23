# EZALTZ monthly sales display

The plugin reads aggregate sales from the EZALTZ stats API using a read-only display token stored in `/etc/inkypi/ezaltz.token`. Keep that file readable only by the service account. Restart InkyPi after installing the plugin, then add EZALTZ to a playlist. Set both the playlist cycle and plugin refresh to 30 minutes.

The dashboard uses UTC sales periods, Monday-start weeks and Bratislava timestamps. The small weekly comparison uses the same elapsed period last week. The primary comparisons use the full previous day, week and month. Totals include all channels. The revenue table shows only Reborn and Instant.

Run `python3 docs/ezaltz/preview.py` and open [the offline preview](index.html) to review synthetic numbers without a device.

![Landscape preview](800x480.png)

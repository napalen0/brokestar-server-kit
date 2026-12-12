# Hosting a Brokestar community server

Unpack the correct archive for your operating system in a new directory. Edit `server.cfg` there.
Register the server in [Keymaster](https://redsuns.ru/dev/) and set `server_key`. Keep this file private.
Allow inbound TCP and UDP on the same game port (default 7788) and outbound HTTPS to Keymaster.
For a home server, forward both protocols to the hosting computer.

To check the configuration and start the scripts once without opening the game port, run
`brokestar-server.exe --config server.cfg --check` on Windows or
`./brokestar-server --config server.cfg --check` on Linux. This does not validate the key.
Start the server with `start.cmd` or `./start.sh`. For Docker Compose, see the package README.
In the console, `resources` lists loaded scripts and `perf` shows server load.

## Linux: run at boot with systemd

Run these commands as root from the extracted Linux package after configuring the server.
Create the service user once:

```sh
useradd --system --user-group --home-dir /var/lib/brokestar --shell /usr/sbin/nologin brokestar
install -m 755 brokestar-server /usr/local/bin/brokestar-server
install -d -o root -g brokestar -m 750 /etc/brokestar
install -m 640 -o root -g brokestar server.cfg /etc/brokestar/community.cfg
install -d -m 755 /usr/local/share/brokestar/resources
cp -R resources/. /usr/local/share/brokestar/resources/
install -m 644 docs/linux/brokestar-server@.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now brokestar-server@community
journalctl -u brokestar-server@community -f
```

The instance name `community` selects `/etc/brokestar/community.cfg`. After updating settings or
scripts, run `systemctl restart brokestar-server@community`. Back up your settings, custom resources
and server data in `/var/lib/brokestar/community/` before upgrading.

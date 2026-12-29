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

## Upgrading to 0.1.6

Use Launcher 1.8.0 with this protocol 22 server. Updating the launcher on a player's PC does not update the server.

1. Stop the server and back up your configuration, resources and data, including the ban list, `data/*.identity.key` and resource storage. Preserve the same working directory and config filename, or configure `identity_key` explicitly. A changed identity can prevent returning players from connecting or finding saved characters. See [transport and identity](sdk21/transport.md).
2. Extract the [release](https://github.com/napalen0/brokestar-server-kit/releases/latest) for your OS into a separate directory. For a native installation, replace the executable, then copy any examples you plan to use from the repository without overwriting local edits. For systemd, use the installed path shown below.
3. Run the configuration check above with your existing configuration, then restart the server. Ask players to update through Brokestar Launcher before connecting.

The 0.1.6 archive starts an empty world without resources (0.1.5 started `welcome`). To migrate older configurations, review the `resources` list and remove entries for files that are no longer installed. Explicitly set `damage = off`, `death_knockdown = off` and `respawn_at_spawn = off` if you want the new template behaviour. Remove old `respawn_point` and `respawn_delay_ms` entries unless your mode needs them. Upgrading an executable does not edit your configuration.

The first start of 0.1.5 or later creates a persistent identity in `data/` unless you configure an existing one. Keep this directory writable by the service account. To enable the new features, see [resource examples](sdk21/README.md) and [death and respawn](sdk21/lives.md).

The server reserves a seat while a player enters, but only hands over vehicle control once the driver is seated. For player-created vehicles, `owner_only_driving = on` reserves the driver's seat for the creator while allowing passengers. This option defaults to `off`.

The updated client uses the host's `voice_radius` for proximity chat. Set it in metres (default `50`, maximum `1000`), or set `voice_radius = 0` to disable voice.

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

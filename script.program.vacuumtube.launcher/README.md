# VacuumTube Launcher for Kodi

This Kodi program add-on starts VacuumTube as a separate full-screen app. It does not block Kodi while VacuumTube is open, so closing VacuumTube returns to the Kodi window underneath it.

The launcher inherits Kodi's graphical-session environment, including the active Wayland or X11 display. That keeps the app in the same desktop session; the compositor chooses the monitor for the new full-screen window.

By default it detects the `startvacuumtube` launcher installed by the CachyOS/AUR package, a `vacuumtube` command on `PATH`, the VacuumTube Flatpak (`rocks.shy.VacuumTube`), or an executable AppImage in `~/Applications` or `~/.local/bin`. If detection misses a custom install, set the command in the add-on settings, for example:

```text
startvacuumtube
```

The default launch argument is `--fullscreen`.

# VacuumTube Launcher for Kodi

This Linux Kodi program add-on starts VacuumTube as a separate full-screen app. It does not block Kodi while VacuumTube is open, so closing VacuumTube returns to the Kodi window underneath it.

## Requirements

- Kodi 21 or later
- A Linux desktop session running Kodi (Wayland or X11)
- The separate VacuumTube desktop application installed and working for the same Linux user

The Kodi add-on only launches VacuumTube; it does not bundle or install the desktop application.

## Install VacuumTube

The Flatpak build is the recommended option if Flatpak and Flathub are configured on your system:

<pre><code>flatpak install flathub rocks.shy.VacuumTube</code></pre>

If Flatpak is not set up yet, follow <a href="https://flathub.org/en/setup">Flathub's setup instructions</a> for your Linux distribution, then run the command above. You can also install VacuumTube from another supported Linux package or use its AppImage.

## Install the Kodi launcher

1. Add the <a href="https://neonlightning.github.io/repo/">NeonLightning Kodi Repository</a> to Kodi and install its repository ZIP.
2. In Kodi, open <b>Add-ons → Install from repository → NeonLightning Repository → Program add-ons</b>.
3. Install <b>VacuumTube Launcher</b>.

The launcher inherits Kodi's graphical-session environment, including the active Wayland or X11 display. That keeps the app in the same desktop session; the compositor chooses the monitor for the new full-screen window.

## Launch detection and custom installs

By default, the add-on detects the <code>startvacuumtube</code> launcher provided by supported CachyOS/AUR installs, a <code>vacuumtube</code> command on <code>PATH</code>, the VacuumTube Flatpak (<code>rocks.shy.VacuumTube</code>), or an executable AppImage in <code>~/Applications</code> or <code>~/.local/bin</code>.

To point it at a custom install, open the add-on's settings in Kodi and set its launch command to the command that starts VacuumTube, for example:

<pre><code>startvacuumtube</code></pre>

The default launch argument is <code>--fullscreen</code>.

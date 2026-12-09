"""Launch VacuumTube as a non-blocking child of Kodi."""

import glob
import os
import shlex
import shutil
import subprocess
import tempfile
import time

import xbmc
import xbmcaddon
import xbmcgui


ADDON = xbmcaddon.Addon()
APP_ID = "rocks.shy.VacuumTube"


def _flatpak_installed():
    flatpak = shutil.which("flatpak")
    if not flatpak:
        return False
    try:
        result = subprocess.run(
            [flatpak, "info", APP_ID],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=8,
            check=False,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _appimage_candidates():
    home = os.path.expanduser("~")
    patterns = (
        os.path.join(home, "Applications", "VacuumTube*.AppImage"),
        os.path.join(home, "Applications", "VacuumTube*.appimage"),
        os.path.join(home, ".local", "bin", "VacuumTube*.AppImage"),
        os.path.join(home, ".local", "bin", "VacuumTube*.appimage"),
    )
    candidates = []
    for pattern in patterns:
        candidates.extend(glob.glob(pattern))
    return [path for path in candidates if os.path.isfile(path) and os.access(path, os.X_OK)]


def _resolve_command():
    configured = ADDON.getSetting("command").strip()
    if configured:
        return shlex.split(configured)

    # The CachyOS/AUR package installs this wrapper instead of a command
    # named "vacuumtube".
    executable = shutil.which("startvacuumtube")
    if executable:
        return [executable]

    executable = shutil.which("vacuumtube")
    if executable:
        return [executable]

    if _flatpak_installed():
        return [shutil.which("flatpak"), "run", APP_ID]

    appimages = _appimage_candidates()
    if appimages:
        return [max(appimages, key=os.path.getmtime)]

    return []


def _arm_kwin_monitor_move(env):
    """Ask KWin to move the next VacuumTube window onto Kodi's output."""
    qdbus = shutil.which("qdbus6") or shutil.which("qdbus")
    if not qdbus or not env.get("DBUS_SESSION_BUS_ADDRESS"):
        xbmc.log("VacuumTube Launcher: KDE window placement service unavailable", xbmc.LOGWARNING)
        return

    plugin_name = "vacuumtube-launcher-%d" % int(time.time() * 1000)
    script = r'''var pluginName = %s;
var targetOutput = null;
var matched = false;

function isKodi(window) {
    var fields = [window.resourceClass, window.resourceName, window.desktopFileName, window.caption];
    for (var i = 0; i < fields.length; ++i) {
        if (String(fields[i] || "").toLowerCase().indexOf("kodi") >= 0) return true;
    }
    return false;
}

function isVacuumTube(window) {
    var fields = [window.resourceClass, window.resourceName, window.desktopFileName, window.caption];
    for (var i = 0; i < fields.length; ++i) {
        if (String(fields[i] || "").toLowerCase().indexOf("vacuumtube") >= 0) return true;
    }
    return false;
}

var active = workspace.activeWindow;
var windows = workspace.stackingOrder;
for (var i = 0; i < windows.length; ++i) {
    if (isKodi(windows[i])) {
        targetOutput = windows[i].output;
        break;
    }
}
if (!targetOutput && active) targetOutput = active.output;

function finish(window) {
    if (matched || !window || !targetOutput) return;
    matched = true;
    workspace.sendClientToScreen(window, targetOutput);
    callDBus("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "unloadScript", pluginName);
}

for (var j = 0; j < windows.length; ++j) {
    if (isVacuumTube(windows[j])) finish(windows[j]);
}
if (!matched) workspace.windowAdded.connect(function(window) {
    if (isVacuumTube(window)) finish(window);
});

var cleanup = new QTimer();
cleanup.setSingleShot(true);
cleanup.timeout.connect(function() {
    callDBus("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "unloadScript", pluginName);
});
cleanup.start(15000);
''' % ('"' + plugin_name + '"')

    try:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".js", prefix="vacuumtube-kwin-", delete=False) as handle:
            handle.write(script)
            script_path = handle.name
        loaded = subprocess.run(
            [qdbus, "org.kde.KWin", "/Scripting", "loadScript", script_path, plugin_name],
            env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, timeout=5, check=False,
        )
        if loaded.returncode != 0:
            xbmc.log("VacuumTube Launcher: KWin could not load monitor helper: %s" % loaded.stderr.strip(), xbmc.LOGWARNING)
            return
        started = subprocess.run(
            [qdbus, "org.kde.KWin", "/Scripting", "start"],
            env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, text=True, timeout=5, check=False,
        )
        if started.returncode != 0:
            xbmc.log("VacuumTube Launcher: KWin could not start monitor helper: %s" % started.stderr.strip(), xbmc.LOGWARNING)
            subprocess.run(
                [qdbus, "org.kde.KWin", "/Scripting", "unloadScript", plugin_name],
                env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=5, check=False,
            )
    except (OSError, subprocess.TimeoutExpired) as exc:
        xbmc.log("VacuumTube Launcher: could not set target monitor: %s" % exc, xbmc.LOGWARNING)
    finally:
        try:
            os.unlink(script_path)
        except (OSError, UnboundLocalError):
            pass


def main():
    command = _resolve_command()
    if not command:
        xbmcgui.Dialog().ok(
            "VacuumTube not found",
            "Install VacuumTube, or set its launch command in this add-on's settings.\n\n"
            "For the Flathub version, enter: flatpak run rocks.shy.VacuumTube",
        )
        return

    arguments = shlex.split(ADDON.getSetting("arguments").strip())
    command.extend(arguments)

    try:
        # Inherit Kodi's Wayland/X11 and desktop-session environment so the
        # external window opens in the same graphical session and display.
        child_env = os.environ.copy()
        _arm_kwin_monitor_move(child_env)
        subprocess.Popen(
            command,
            env=child_env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
    except (OSError, ValueError) as exc:
        xbmc.log("VacuumTube Launcher: failed to start app: %s" % exc, xbmc.LOGERROR)
        xbmcgui.Dialog().ok(
            "Could not launch VacuumTube",
            "Check the command in this add-on's settings.\n\n%s" % exc,
        )


main()

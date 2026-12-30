<div align="center">

<img src="assets/icon.svg" alt="Big Picture BGM Icon" width="100" height="100">

# Big Picture BGM

![GitHub Release](https://img.shields.io/github/v/release/nicholasbrantley/big-picture-bgm) ![GitHub Issues](https://img.shields.io/github/issues/nicholasbrantley/big-picture-bgm) ![GitHub Issues](https://img.shields.io/github/issues-closed/nicholasbrantley/big-picture-bgm) ![GitHub License](https://img.shields.io/github/license/nicholasbrantley/big-picture-bgm) ![GitHub Repo stars](https://img.shields.io/github/stars/nicholasbrantley/big-picture-bgm) 

A small utility to add background music to Steam Big Picture Mode menus.

<figure>
<img src="assets/overlay.png" alt="Big Picture BGM Screenshot">
<figcaption><em>Screenshot showing the overlay in Steam Big Picture Mode.</em></figcaption>
</figure>

</div>

## Features

- **Menu music**: Play background music in Steam Big Picture Mode. 📻
- **Autopause and autoresume**: Playback pauses when a game starts or when Big Picture Mode is not the active window, and resumes when returning to the menu. ⏯️
- **Shuffle**: Playlist shuffles automatically. 🔀
- **File support**: Plays `.mp3`, `.wav`, `.flac`, and `.ogg` files. 📂
- **System tray**: Quickly skip, mute, rescan music, or reload settings from the Windows system tray. 🎛️
- **GUI overlay**: Display the current song in Big Picture Mode's bottom bar. ℹ️
- **Customizable settings**: Configure settings like music folder, volume, fade, and crossfade. ⚙️
- **Autoscaling**: Overlay size scales with Big Picture Mode's interface. 📏
- **Add BGM to any program**: Change the window title setting to play background music in any program, not just Steam Big Picture Mode. 📝

## Installation

> [!IMPORTANT]
> Big Picture BGM currently only supports **Windows**.

1. Download the latest release from the [releases page](https://github.com/nicholasbrantley/Big-Picture-BGM/releases).
2. Drop your music files into the `music/` folder.
3. *(Optional)* Install the font [Motiva Sans Bold](https://font.download/font/motiva-sans) so the overlay matches Steam's interface.
4. Launch `BigPictureBGM.exe` and Steam in Big Picture Mode.
5. Enjoy your background music in Steam Big Picture Mode! 
6. *(Optional)* Set Big Picture BGM to run at startup.

## Settings

Adjust settings in the `settings.json` file located in the executable's directory.

| Key | Default Value | Allowed Values | Description |
|-----|---------------|----------------|-------------|
| `music_folder` | music | *a relative or absolute folder path* | The directory containing the music files |
| `window_title` | Steam Big Picture Mode | *any text* | The window title of the program to match for playing background music |
| `volume` | 0.4 | 0.0-1.0 | The volume level for the background music |
| `resume_delay_ms` | 1500 | *number* | Delay before starting/resuming playback (in milliseconds) |
| `fade_duration_ms` | 500 | *number* | Fade in/out duration (in milliseconds) |
| `crossfade_duration_ms` | 3000 | *number* | Crossfade duration between songs (in milliseconds) |
| `overlay` | true | true/false | Toggles the now playing overlay in Big Picture Mode's bottom bar |
| `overlay_sync_scale` | true | true/false | Scale the overlay with Steam's Big Picture Mode Display scaling |
| `overlay_show_duration_ms` | 0 | *number* | How long to show overlay after starting/song change before hiding (in milliseconds); 0 = always show while music plays |
| `overlay_margin_bottom` | 0.0 | 0-100 | Distance from the screen bottom, as a % of screen height |
| `overlay_height` | 5.28 | 0-100 | Overlay height (and text size) at Steam's default display scaling, as a percentage of screen height |
| `overlay_vertical_offset` | 0.0 | *number* | Move the text up, as a % of the overlay height |


## Building

Building the application from source requires Windows, PowerShell, [Python 3.15](https://www.python.org/)+, and [uv](https://docs.astral.sh/uv/).

1. Clone the repository
2. Install the required dependencies using uv:
   ```shell
   uv install
   ```
3. Run `build.ps1` to build the application.

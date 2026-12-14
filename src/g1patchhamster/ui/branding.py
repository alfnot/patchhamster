"""The application icon, assembled from the sizes that ship with it.

One QIcon carrying every PNG, rather than one PNG scaled on demand. Qt
picks the nearest size and scales from there, and the difference is not
subtle at 16px: the hamster's eyes are 4 units across in a 100-unit
drawing, so a 512px master shrunk by the toolkit turns them to mud, while
the hand-made 16px file keeps them. Titlebar, task list and Alt-Tab all
ask for different sizes on the same desktop, so all of them are supplied.

Loaded from disk rather than compiled into a Qt resource file: the assets
are already installed as package data (see pyproject.toml), and a .qrc
would add a build step that has to be re-run every time the artwork
changes - a step that is easy to forget and silent when forgotten.

Deliberately NOT here: the hicolor theme directories and the .desktop
file that make the icon show up in menus and in the launcher. That is
system-wide registration and belongs to packaging (Arbeitspaket 10). This
module only answers "what does this window wear".
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon, QPixmap

#: Where the artwork lives. Same idiom as theme.py's check mark.
ICON_DIR = Path(__file__).with_name("assets") / "icon"

#: Every size that ships. 1024 is included even though no desktop asks for
#: it today - HiDPI scaling does, and an icon that runs out of resolution
#: is worse than one carrying an unused file.
ICON_SIZES = (16, 32, 64, 128, 256, 512, 1024)

#: How big the hamster sits next to the brand mark in the app's own header.
#: Chosen to be a size that *ships as its own file* rather than a number
#: that looks right: at 32 the header shows icon-32.png pixel for pixel at
#: 1x and icon-64.png at 2x, so nothing is ever downscaled from the 1024px
#: master. A value like 30 or 36 would look almost the same and would put
#: a resampler in the path at every scale factor.
HEADER_ICON_PX = 32


def icon_path(size: int) -> Path:
    """The file for one size. Not validated - see `app_icon`."""
    return ICON_DIR / f"icon-{size}.png"


def app_icon() -> QIcon:
    """The window icon, with every shipped size added.

    Missing files are skipped rather than raised on. An icon is decoration:
    a window with the wrong picture is a blemish, a window that refuses to
    open because a PNG went missing during packaging is a broken program.
    `test_every_declared_icon_size_is_actually_there` is what makes sure
    that leniency never has to be used.
    """
    icon = QIcon()
    for size in ICON_SIZES:
        path = icon_path(size)
        if not path.is_file():
            continue
        pixmap = QPixmap(str(path))
        if not pixmap.isNull():
            icon.addPixmap(pixmap)
    return icon


def header_pixmap(device_pixel_ratio: float = 1.0) -> QPixmap:
    """The hamster as it appears inside the app's own header bar.

    Asked of the QIcon rather than loaded from one file, so the right
    source is picked per scale factor: 32 at 1x, 64 at 2x, 48 on a 1.5x
    desktop (where Qt takes the 64 and comes down one step, rather than
    all the way from 1024). `test_the_header_icon_is_not_downscaled_from_
    the_master` holds the 1x and 2x cases to their exact files.
    """
    pixmap = app_icon().pixmap(
        QSize(HEADER_ICON_PX, HEADER_ICON_PX), device_pixel_ratio)
    pixmap.setDevicePixelRatio(device_pixel_ratio)
    return pixmap

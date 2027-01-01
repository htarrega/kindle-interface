# Kindle interface

Starting point: the home app of the Kindle Paperwhite 5 on firmware 5.19.2, **exactly as Amazon ships it**. Nothing is changed in this commit; every later commit builds on it.

What the original looks like:

- Two tabs at the bottom: Home and Library.
- Home shows recommendations.
- A search bar with a store button next to it.
- The library is a grid of covers, each with a three-dot button and a mark when it is downloaded.
- Read / Unread filters are inside a menu.
- Collections may be drawn as grey boxes.

Amazon's app cannot be published here. It is identified by its SHA-256, and you use the copy on your own Kindle (`/app/KPPMainApp/js/KPPMainApp.js.hbc`):

```sh
./build.sh KPPMainApp.original.hbc KPPMainApp.js.hbc
```

At this commit `build.sh` only checks that it is the 5.19.2 app and copies it, byte for byte.

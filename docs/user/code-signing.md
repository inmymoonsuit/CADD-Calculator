# Code signing policy

How CADD Calculator's downloads are built, who signs and approves them, and how you can
check one. The project follows SignPath Foundation's
[conditions for open-source projects](https://signpath.org/terms) (checked 2026-10-25),
whichever signing service it uses. The decision behind this page is
[ADR-0022](../dev/decisions/0022-distribution-and-signing.md).

## Status

**Downloads aren't signed yet.** Signing comes with the first releases, through either
[SignPath Foundation](https://signpath.org)'s free signing for open-source projects or
Microsoft Artifact Signing under the maintainer's name. The maintainer hasn't chosen yet.
This page will name the service then. If it's SignPath, Windows will show
"SignPath Foundation" as the publisher, and this page will carry SignPath's attribution.

Until then, Windows shows "Windows protected your PC" for the installer, and macOS asks you
to allow the app in System Settings > Privacy & Security.

## Who builds

* Every download is built by this repository's release workflow
  (`.github/workflows/release.yml`), on GitHub-hosted runners, from a version tag. Nothing
  is built or signed on anyone's own computer.
* The build's settings come from the repository: the workflow, `packaging/build.py`, and
  the locked dependencies in `uv.lock`. Every action the workflows use, GitHub's own
  included, is pinned to an exact commit, with its version beside it, and Dependabot
  proposes updates.
* Only the unbranded edition is built and signed there. Branded editions are built
  elsewhere and never signed under this policy
  ([ADR-0008](../dev/decisions/0008-licensing-and-third-party-assets.md), item 4).

## Who does what

| Role | Who | What they may do |
|---|---|---|
| Authors | the maintainer, [@inmymoonsuit](https://github.com/inmymoonsuit) | change the source without further review |
| Reviewers | the maintainer | review every change from anyone without commit rights (pull requests) before it's merged |
| Approvers | the maintainer | approve each signing request, by hand, for one release at a time |

Committers are the repository's collaborators with write access. Today that's the
maintainer alone.

## The review before a release

1. Code reaches `main` through a pull request, which is reviewed before it's merged. The
   review pays as much attention to build scripts and workflows as to the app, since they
   decide what gets built.
2. The maintainer approves every merge and every push to `main`. A documentation-only
   change is sometimes pushed straight to `main`, with that approval.
3. CI passes on Windows, macOS, and Linux: lint, types, the import-layer check, the tests,
   and a build of each platform's app that starts it and checks it (a smoke test).
4. A release is built from a version tag on reviewed code. The maintainer, the only
   committer, creates version tags; before signing is switched on, a tag ruleset will make
   sure no one else can. The release workflow builds a **draft** release from the tag, and the
   maintainer checks its files, then publishes it by hand.
5. Signing, once it's switched on, waits for the maintainer to approve it by hand, for one
   release at a time, in the workflow's `release-signing` environment (and, with SignPath,
   again in SignPath). A release is never signed automatically.

## Accounts

The maintainer's GitHub account, which every change to this repository goes through, has
two-factor authentication on. In the maintainer's words, on 2026-10-25: "Yes, two-factor
authentication is on for my GitHub account." Anyone given write access later
must turn it on first. The signing service's account will need it too, before signing is
switched on, as SignPath's conditions require.

## Checking a download

* **The publisher (Windows, once signed):** right-click the installer, choose Properties,
  then Digital Signatures. It should name the signing service's certificate holder.
* **The checksum:** each release attaches a `SHA256SUMS` file. Compare it with your
  download's hash, for example `certutil -hashfile <file> SHA256` on Windows, or
  `shasum -a 256 <file>` on macOS and Linux.
* **The build's origin:** each release's files carry a GitHub artifact attestation.
  With the GitHub CLI, run
  `gh attestation verify <file> --repo inmymoonsuit/CADD-Calculator`. It confirms that this
  repository's workflow built the file. The Python package on PyPI carries PyPI's own
  attestations, shown on each file's page there.

## Privacy

CADD Calculator makes no network calls. It doesn't send any information to other
computers, now or in the background, and it has no telemetry
([ADR-0009](../dev/decisions/0009-packaging-and-distribution.md)). The packaged app doesn't
even include Qt's network module. None of the third-party components it bundles sends data
anywhere ([third-party notices](../../THIRD_PARTY_NOTICES.md)).

The app saves your preferences in one small file on your computer, and nothing is sent
anywhere. Where it is, and how to remove it, is below.

## Removing the app

* **Windows (installer):** Settings > Apps > Installed apps, then CADD Calculator >
  Uninstall. In the Start menu you can also right-click CADD Calculator and choose
  Uninstall, which opens the same list. The installer adds no separate uninstall shortcut.
* **Windows (zip):** delete the folder.
* **macOS:** move the app to the Trash.
* **Linux:** delete the AppImage, or the folder you unpacked the `.tar.gz` into.

This leaves your preferences, so a reinstall keeps them. To remove them too, delete their
folder:

* **Windows:** `%APPDATA%\CADD Calculator`
* **macOS:** `~/Library/Application Support/CADD Calculator`
* **Linux:** `~/.config/cadd-calculator`, or `cadd-calculator` in `$XDG_CONFIG_HOME` if
  you've set it
* **Flatpak, once it's on Flathub:** `flatpak uninstall --delete-data
  io.github.inmymoonsuit.CADDCalculator` removes the app and its preferences together.

If you set `CADDCALC_CONFIG_DIR`, the app keeps them in that folder instead.

# WorldHouse Builder Android: GitHub APK build

This repository contains the Python/Kivy source and GitHub Actions configuration.

1. On GitHub, open the **Actions** tab and select **Build WorldHouse Android APK**.
2. The workflow starts automatically when code is pushed to `main`. You can also choose **Run workflow**.
3. Wait for the build to finish. If it succeeds, open its run and download the **WorldHouse-Builder-Android-APK** artifact.
4. Extract the artifact ZIP to find the installable `.apk` file.
5. An APK exists only after the build completes successfully. This is a debug development build, not a Play Store release.

The app icon is generated using standard Python by `assets/create_icon.py` before the Android compilation. Source-model tests run first. If the build fails, open the failed step and review its logs.

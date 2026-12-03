# Platform setup (after `flutter create .`)

This folder holds only the Dart code. Generate the native folders first:

    cd flutter_app
    flutter create --org com.example --project-name simplifier_app .
    flutter pub get

## Android
- `android/app/build.gradle`: set `minSdkVersion 21` (ML Kit needs 21+).
- `android/app/src/main/AndroidManifest.xml`, inside `<manifest>`:

      <uses-permission android:name="android.permission.INTERNET"/>
      <uses-permission android:name="android.permission.CAMERA"/>

  For a plain-HTTP dev server add `android:usesCleartextTraffic="true"` to `<application>`.
  Use HTTPS in production.

## iOS
- `ios/Podfile`: `platform :ios, '15.5'` (ML Kit requirement).
- `ios/Runner/Info.plist`:

      <key>NSCameraUsageDescription</key><string>Scan text to simplify it</string>
      <key>NSPhotoLibraryUsageDescription</key><string>Pick a photo of text</string>

## Run

    flutter run --dart-define=API_URL=http://10.0.2.2:8000     # Android emulator
    flutter run --dart-define=API_URL=http://192.168.1.10:8000 # real phone (your LAN IP)

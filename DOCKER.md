# Сборка NetSpeed через Docker Desktop

Код приложения (`main.py`, `SpeedService.java`, `service_manifest.xml` и
`buildozer.spec`) перенесён из `NetSpeed.docx`. Docker заменяет описанные там
WSL и локальное Linux окружение; параметры приложения оставлены по инструкции.
Сборка использует стабильную платформу API 36, минимальная версия остаётся
Android 8.0 (API 26). Android 17 обратно совместим с приложениями, собранными
на API 36. Для сборки именно с target API 37 сейчас нужен preview SDK Android 17.
Предупреждение Buildozer о запуске от root отключено, потому что контейнер
использует root для записи в подключённую папку Windows.
Образ также включает `libltdl-dev`, нужный libffi при запуске autoreconf.
Foreground-служба `SpeedService` объявлена в отдельном процессе Android,
чтобы закрытие экрана приложения из списка недавних задач не завершало
измерение вместе с процессом Kivy. Уведомление использует канал повышенной
важности без звука и вибрации, категорию `STATUS` и фиксированное время события.
Его `Notification.Builder` создаётся один раз при запуске службы. Эти настройки
могут влиять на ранжирование, но точный порядок значков Android/Samsung всё
равно определяет самостоятельно.

Перед запуском Buildozer вручную устанавливаются `platform-tools`,
`platforms;android-36` и `build-tools;36.1.0`. Это обходит выбор Buildozer 1.6.0,
который в текущем SDK index неверно формирует имя preview Build Tools 38.

## 1. Запустить Docker Desktop

Убедись, что Docker Desktop запущен и использует Linux containers. В PowerShell
из этой папки проверь:

```powershell
docker info
```

## 2. Создать образ сборки

```powershell
docker build -t netspeed-build .
```

## 3. Открыть контейнер

```powershell
docker run --rm -it `
  -v "${PWD}:/workspace" `
  -v "netspeed-buildozer:/root/.buildozer" `
  netspeed-build
```

Каталог проекта подключён в `/workspace`, поэтому исходники и собранный APK
останутся в папке Windows. Именованный том сохраняет Android SDK, NDK, Gradle
и кэш между запусками контейнера.

## 4. Собрать APK

Уже внутри контейнера, если Android SDK/NDK и python-for-android уже
инициализированы:

```bash
python3 -m py_compile main.py
python3 patch_android_manifest_template.py
buildozer -v android debug
```

Скрипт переносит слот `extra_manifest_xml` из корня в `<application>`, где
Android ожидает объявление `SpeedService`. При первой сборке на пустом томе
сначала запусти `buildozer -v android debug`, чтобы Buildozer скачал и создал
шаблоны python-for-android. Эта первая попытка остановится на проверке
манифеста; затем запусти скрипт и повтори `buildozer -v android debug`.
Если Buildozer запросит лицензию, введи `y`.

Готовый APK: `bin/netspeed-1.0.0-arm64-v8a-debug.apk`.
Проверенная сборка имеет package id `org.example.netspeed`, minSdk 26,
targetSdk 36 и ABI arm64-v8a. APK прошёл Gradle и проверку подписи v2.

## 5. Повторный запуск

В PowerShell снова запусти команду `docker run` из шага 3. Кэш SDK останется
в томе `netspeed-buildozer`, а исходники будут актуальны из папки проекта.

Для полной пересборки внутри контейнера:

```bash
buildozer android clean
buildozer -v android debug
```

## Подключить телефон через ADB

На Windows установи Android Platform Tools и используй `adb.exe` из PowerShell,
как описано в исходном документе. После сборки установи APK командой:

```powershell
adb install -r .\bin\netspeed-1.0.0-arm64-v8a-debug.apk
```

Android 17 использует API 37. В доступном стабильном SDK есть API 36; APK
собран с targetSdk 36 и minSdk 26. APK установлен и запущен на устройстве
Android 17 / API 37; Android открыл главный экран без ошибки запуска.

Отладочный APK автоматически подписывается сертификатом Android Debug. Для
публикации используется постоянный release keystore `netspeed-release`. Его
файл и локальные данные подписи находятся в `signing/`; эта папка исключена из
Git.

Собрать подписанный APK версии из `buildozer.spec` можно из PowerShell:

```powershell
docker run --rm `
  -v "${PWD}:/workspace" `
  -v "netspeed-buildozer:/root/.buildozer" `
  netspeed-build bash -lc 'cd /workspace && set -a && source signing/.env && set +a && buildozer -v android release'
```

Готовый APK появится в `bin/` с суффиксом `-release.apk`. Для всех следующих
обновлений нужно подписывать приложение тем же ключом. Сделай защищённые
резервные копии `signing/netspeed-release.jks` и `signing/.env` и храни их
отдельно от репозитория. Потеря ключа или пароля не позволит выпускать
обновления, устанавливаемые поверх этой версии. Debug APK подписан другим
сертификатом и не устанавливается поверх release APK.

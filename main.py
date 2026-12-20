# ============================================================
# NetSpeed
# Приложение для мониторинга скорости сетевого соединения
# ============================================================

# Модуль для работы со временем.
import time

# Основной класс приложения Kivy.
from kivy.app import App

# Контейнер для вертикального и горизонтального
# расположения элементов интерфейса.
from kivy.uix.boxlayout import BoxLayout

# Текстовые элементы интерфейса.
from kivy.uix.label import Label

# Кнопки.
from kivy.uix.button import Button

# Планировщик периодических задач.
from kivy.clock import Clock

# Определение операционной системы.
from kivy.utils import platform

# Настройка окна приложения.
from kivy.core.window import Window

# Преобразование размеров с учётом плотности экрана.
from kivy.metrics import dp


# ============================================================
# Импорт Android-библиотек
# ============================================================

# Данный блок выполняется только на Android.
# Благодаря этому интерфейс можно открыть и на компьютере.

if platform == "android":

    # Позволяет получать доступ к Java-классам из Python.
    from jnius import autoclass

    # Функции для проверки и запроса разрешений Android.
    from android.permissions import (
        request_permissions,
        check_permission
    )

    # Получаем доступ к системному счётчику трафика.
    TrafficStats = autoclass("android.net.TrafficStats")

    # Основная Activity приложения Kivy.
    PythonActivity = autoclass(
        "org.kivy.android.PythonActivity"
    )

    # Intent используется для запуска служб Android.
    Intent = autoclass("android.content.Intent")

    # Класс для определения версии Android.
    AndroidVersion = autoclass("android.os.Build$VERSION")


# ============================================================
# Функция преобразования скорости
# ============================================================

def format_speed(speed):
    """
    Принимает скорость в байтах в секунду.

    Возвращает строку с удобными единицами измерения.
    """

    # Отрицательная скорость невозможна.
    speed = max(0, speed)

    # Единицы измерения.
    units = ["B/s", "KB/s", "MB/s", "GB/s"]

    # Перебираем единицы измерения.
    for unit in units:

        # Если число меньше 1024,
        # дальнейшее преобразование не требуется.
        if speed < 1024 or unit == units[-1]:

            # Оставляем один знак после запятой.
            return f"{speed:.1f} {unit}"

        # Переходим к следующей единице измерения.
        speed /= 1024


# ============================================================
# Основной класс приложения
# ============================================================

class NetSpeedApp(App):

    def build(self):
        """
        Метод build вызывается при создании приложения.

        Здесь формируется весь графический интерфейс.
        """

        # Название приложения.
        self.title = "NetSpeed"

        # Устанавливаем тёмный цвет фона.
        # Цвет задаётся в формате RGBA.
        Window.clearcolor = (
            0.06,
            0.08,
            0.12,
            1
        )

        # Предыдущие показания счётчиков трафика.
        self.previous_rx = None
        self.previous_tx = None

        # Время предыдущего измерения.
        self.previous_time = None

        # Создаём основной вертикальный контейнер.
        layout = BoxLayout(
            orientation="vertical",
            padding=dp(24),
            spacing=dp(12)
        )

        # ----------------------------------------------------
        # Заголовок приложения
        # ----------------------------------------------------

        title = Label(
            text="NetSpeed",
            font_size="34sp",
            bold=True,
            color=(1, 1, 1, 1)
        )

        layout.add_widget(title)

        # ----------------------------------------------------
        # Заголовок входящей скорости
        # ----------------------------------------------------

        download_title = Label(
            text="Скорость загрузки",
            font_size="19sp",
            color=(0.7, 0.75, 0.85, 1)
        )

        layout.add_widget(download_title)

        # ----------------------------------------------------
        # Значение входящей скорости
        # ----------------------------------------------------

        self.download_label = Label(
            text="0.0 B/s",
            font_size="36sp",
            bold=True,
            color=(0.1, 0.9, 0.55, 1)
        )

        layout.add_widget(self.download_label)

        # ----------------------------------------------------
        # Заголовок исходящей скорости
        # ----------------------------------------------------

        upload_title = Label(
            text="Скорость отдачи",
            font_size="19sp",
            color=(0.7, 0.75, 0.85, 1)
        )

        layout.add_widget(upload_title)

        # ----------------------------------------------------
        # Значение исходящей скорости
        # ----------------------------------------------------

        self.upload_label = Label(
            text="0.0 B/s",
            font_size="36sp",
            bold=True,
            color=(0.2, 0.65, 1, 1)
        )

        layout.add_widget(self.upload_label)

        # ----------------------------------------------------
        # Кнопка запуска фоновой службы
        # ----------------------------------------------------

        self.start_button = Button(
            text="Запустить мониторинг",
            font_size="18sp",
            size_hint_y=None,
            height=dp(60),
            background_normal="",
            background_color=(0.05, 0.65, 0.35, 1)
        )

        # При нажатии вызывается метод start_monitoring.
        self.start_button.bind(
            on_release=self.start_monitoring
        )

        layout.add_widget(self.start_button)

        # ----------------------------------------------------
        # Кнопка остановки фоновой службы
        # ----------------------------------------------------

        self.stop_button = Button(
            text="Остановить мониторинг",
            font_size="18sp",
            size_hint_y=None,
            height=dp(60),
            background_normal="",
            background_color=(0.8, 0.2, 0.2, 1)
        )

        # При нажатии вызывается метод stop_monitoring.
        self.stop_button.bind(
            on_release=self.stop_monitoring
        )

        layout.add_widget(self.stop_button)

        # ----------------------------------------------------
        # Строка состояния приложения
        # ----------------------------------------------------

        self.status_label = Label(
            text="Готово к работе",
            font_size="15sp",
            halign="center",
            valign="middle",
            color=(0.8, 0.8, 0.8, 1)
        )

        # Разрешаем перенос длинных строк.
        self.status_label.bind(
            size=lambda widget, size: setattr(
                widget, "text_size", size
            )
        )

        layout.add_widget(self.status_label)

        # ----------------------------------------------------
        # Запуск обновления данных на экране приложения
        # ----------------------------------------------------

        if platform == "android":

            # Вызываем update_speed каждую секунду.
            Clock.schedule_interval(
                self.update_speed,
                1
            )

            # Получаем первые показания счётчиков.
            self.update_speed(0)

        else:

            # При запуске на компьютере Android API недоступен.
            self.status_label.text = (
                "Демонстрация интерфейса.\n"
                "Измерение доступно на Android."
            )

        # Возвращаем готовый интерфейс.
        return layout

    # ========================================================
    # Обновление текущей скорости
    # ========================================================

    def update_speed(self, dt):
        """
        Получаем текущие счётчики сети и рассчитываем
        скорость загрузки и отдачи.
        """

        try:

            # Общее количество принятых байтов.
            current_rx = TrafficStats.getTotalRxBytes()

            # Общее количество отправленных байтов.
            current_tx = TrafficStats.getTotalTxBytes()

            # Получаем значение монотонного таймера.
            current_time = time.monotonic()

            # Некоторые устройства могут не поддерживать
            # получение системной статистики.
            if current_rx < 0 or current_tx < 0:

                self.status_label.text = (
                    "Счётчики трафика недоступны"
                )

                return

            # Для расчёта скорости необходимо иметь
            # как минимум два измерения.
            if self.previous_time is not None:

                # Вычисляем прошедшее время.
                elapsed = (
                    current_time - self.previous_time
                )

                # Проверяем, что время больше нуля.
                if elapsed > 0:

                    # Рассчитываем входящую скорость.
                    download_speed = (
                        current_rx - self.previous_rx
                    ) / elapsed

                    # Рассчитываем исходящую скорость.
                    upload_speed = (
                        current_tx - self.previous_tx
                    ) / elapsed

                    # Обновляем значения на экране.
                    self.download_label.text = (
                        format_speed(download_speed)
                    )

                    self.upload_label.text = (
                        format_speed(upload_speed)
                    )

            # Запоминаем текущие значения.
            # При следующем вызове они станут предыдущими.
            self.previous_rx = current_rx
            self.previous_tx = current_tx
            self.previous_time = current_time

        except Exception as error:

            # В случае ошибки выводим информацию.
            self.status_label.text = (
                f"Ошибка измерения: {error}"
            )

    # ========================================================
    # Запуск мониторинга
    # ========================================================

    def start_monitoring(self, instance):
        """
        Проверяем разрешение на уведомления
        и запускаем фоновую службу.
        """

        if platform != "android":

            self.status_label.text = (
                "Фоновая служба доступна только на Android"
            )

            return

        try:

            # Начиная с Android 13 необходимо запросить
            # разрешение на отображение уведомлений.
            if AndroidVersion.SDK_INT >= 33:

                permission = (
                    "android.permission.POST_NOTIFICATIONS"
                )

                # Проверяем наличие разрешения.
                if not check_permission(permission):

                    self.status_label.text = (
                        "Разрешите показ уведомлений"
                    )

                    # Показываем системное окно запроса.
                    request_permissions(
                        [permission],
                        self.permission_callback
                    )

                    return

            # Если разрешение уже есть,
            # запускаем службу.
            self.launch_service()

        except Exception as error:

            self.status_label.text = (
                f"Ошибка запуска: {error}"
            )

    # ========================================================
    # Обработка разрешения
    # ========================================================

    def permission_callback(self, permissions, results):
        """
        Android вызывает этот метод после того,
        как пользователь ответил на запрос разрешения.
        """

        if results and all(results):

            # Возвращаемся в основной поток Kivy.
            Clock.schedule_once(
                self.launch_service,
                0
            )

        else:

            Clock.schedule_once(
                self.permission_denied,
                0
            )

    def permission_denied(self, dt):

        self.status_label.text = (
            "Для индикатора необходимо\n"
            "разрешить уведомления"
        )

    # ========================================================
    # Непосредственный запуск Java-службы
    # ========================================================

    def launch_service(self, *args):

        try:

            # Получаем текущую Activity Android.
            activity = PythonActivity.mActivity

            # Создаём объект Intent.
            intent = Intent()

            # Указываем класс фоновой службы,
            # которую необходимо запустить.
            intent.setClassName(
                activity.getPackageName(),
                "org.example.netspeed.SpeedService"
            )

            # Начиная с Android 8 используется специальный
            # метод запуска foreground-службы.
            if AndroidVersion.SDK_INT >= 26:

                activity.startForegroundService(intent)

            else:

                activity.startService(intent)

            self.status_label.text = (
                "Команда запуска отправлена"
            )

        except Exception as error:

            self.status_label.text = (
                f"Ошибка службы: {error}"
            )

    # ========================================================
    # Остановка мониторинга
    # ========================================================

    def stop_monitoring(self, instance):

        if platform != "android":
            return

        try:

            # Получаем текущую Activity.
            activity = PythonActivity.mActivity

            # Создаём Intent для нашей службы.
            intent = Intent()

            intent.setClassName(
                activity.getPackageName(),
                "org.example.netspeed.SpeedService"
            )

            # Останавливаем службу.
            stopped = activity.stopService(intent)

            if stopped:

                self.status_label.text = (
                    "Фоновый мониторинг остановлен"
                )

            else:

                self.status_label.text = (
                    "Фоновая служба не запущена"
                )

        except Exception as error:

            self.status_label.text = (
                f"Ошибка остановки: {error}"
            )

    # ========================================================
    # Сворачивание приложения
    # ========================================================

    def on_pause(self):
        """
        Разрешаем Kivy приостановить приложение
        без его намеренного завершения.

        Java-служба при этом продолжает работать.
        """

        return True

    def on_resume(self):
        """
        Вызывается после возвращения в приложение.
        """

        # Сбрасываем предыдущее измерение, чтобы
        # не показывать среднюю скорость за всё время,
        # пока приложение было свёрнуто.
        self.previous_time = None

        if platform == "android":

            self.update_speed(0)


# ============================================================
# Точка входа в приложение
# ============================================================

if __name__ == "__main__":

    # Создаём экземпляр приложения и запускаем его.
    NetSpeedApp().run()

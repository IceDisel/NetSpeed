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

# Отдельные экраны мониторинга и информации о приложении.
from kivy.uix.screenmanager import Screen, ScreenManager

# Прокручиваемый текст для раздела «О программе».
from kivy.uix.scrollview import ScrollView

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

    # Версия приложения, показанная в разделе «О программе».
    app_version = "1.1.0"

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

        # Состояние фонового мониторинга и его обновления.
        self.monitoring = False
        self.update_event = None

        # Создаём менеджер экранов.
        screen_manager = ScreenManager()

        # Создаём экран мониторинга.
        monitor_screen = Screen(name="monitor")

        # Создаём основной вертикальный контейнер.
        layout = BoxLayout(
            orientation="vertical",
            padding=dp(24),
            spacing=dp(12)
        )

        monitor_screen.add_widget(layout)
        screen_manager.add_widget(monitor_screen)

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
        # Одна кнопка запуска и остановки мониторинга.
        # ----------------------------------------------------

        self.monitor_button = Button(
            text="Запустить мониторинг",
            font_size="18sp",
            size_hint_y=None,
            height=dp(60),
            background_normal="",
            background_color=(0.05, 0.65, 0.35, 1)
        )

        # Обработчик сам выбирает запуск или остановку.
        self.monitor_button.bind(
            on_release=self.toggle_monitoring
        )

        layout.add_widget(self.monitor_button)

        # Переход к отдельному экрану с описанием приложения.
        about_button = Button(
            text="О программе",
            font_size="16sp",
            size_hint_y=None,
            height=dp(48),
            background_normal="",
            background_color=(0.16, 0.22, 0.32, 1)
        )
        about_button.bind(
            on_release=lambda instance: setattr(
                screen_manager, "current", "about"
            )
        )
        layout.add_widget(about_button)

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
        # Восстанавливаем состояние службы после открытия экрана.
        # ----------------------------------------------------

        if platform == "android":

            self.sync_monitoring_state()

        else:

            # При запуске на компьютере Android API недоступен.
            self.status_label.text = (
                "Демонстрация интерфейса.\n"
                "Измерение доступно на Android."
            )

        # ----------------------------------------------------
        # Экран «О программе»
        # ----------------------------------------------------

        about_screen = Screen(name="about")
        about_layout = BoxLayout(
            orientation="vertical",
            padding=dp(24),
            spacing=dp(16)
        )

        about_title = Label(
            text="О программе",
            font_size="28sp",
            bold=True,
            size_hint_y=None,
            height=dp(54),
            color=(1, 1, 1, 1)
        )
        about_layout.add_widget(about_title)

        about_scroll = ScrollView(do_scroll_x=False)
        about_text = Label(
            text=(
                f"NetSpeed {self.app_version}\n\n"
                "Приложение показывает текущую скорость "
                "загрузки и отдачи данных.\n\n"
                "При включённом мониторинге скорость также "
                "отображается значком в строке состояния Android. "
                "Фоновая служба продолжает работу, когда окно "
                "приложения свёрнуто или закрыто из списка последних.\n\n"
                "Для запуска фонового индикатора требуется "
                "разрешить уведомления."
            ),
            font_size="17sp",
            halign="left",
            valign="top",
            size_hint_y=None,
            color=(0.82, 0.86, 0.92, 1)
        )
        about_text.bind(
            width=lambda widget, width: setattr(
                widget, "text_size", (width, None)
            )
        )
        about_text.bind(
            texture_size=lambda widget, size: setattr(
                widget, "height", size[1]
            )
        )
        about_scroll.add_widget(about_text)
        about_layout.add_widget(about_scroll)

        back_button = Button(
            text="Назад",
            font_size="17sp",
            size_hint_y=None,
            height=dp(52),
            background_normal="",
            background_color=(0.16, 0.22, 0.32, 1)
        )
        back_button.bind(
            on_release=lambda instance: setattr(
                screen_manager, "current", "monitor"
            )
        )
        about_layout.add_widget(back_button)

        about_screen.add_widget(about_layout)
        screen_manager.add_widget(about_screen)

        # Возвращаем готовый интерфейс.
        return screen_manager

    # ========================================================
    # Синхронизация состояния мониторинга
    # ========================================================

    def is_monitoring(self):
        """Проверяем наличие foreground-уведомления службы."""

        if platform != "android":
            return False

        try:
            activity = PythonActivity.mActivity
            notification_manager = activity.getSystemService(
                "notification"
            )

            for notification in notification_manager.getActiveNotifications():
                if notification.getId() == 1001:
                    return True

        except Exception:
            return False

        return False

    def sync_monitoring_state(self):
        """Обновляем кнопку и сбор показаний по состоянию службы."""

        self.set_monitoring_state(
            self.is_monitoring(),
            status=None
        )

    def set_monitoring_state(self, active, status=None):

        self.monitoring = active

        if active:
            self.monitor_button.text = "Остановить мониторинг"
            self.monitor_button.background_color = (
                0.8, 0.2, 0.2, 1
            )

            if self.update_event is None:
                self.update_event = Clock.schedule_interval(
                    self.update_speed,
                    1
                )

            self.update_speed(0)

            if status is None:
                self.status_label.text = "Мониторинг запущен"

        else:
            self.monitor_button.text = "Запустить мониторинг"
            self.monitor_button.background_color = (
                0.05, 0.65, 0.35, 1
            )

            if self.update_event is not None:
                self.update_event.cancel()
                self.update_event = None

            self.previous_rx = None
            self.previous_tx = None
            self.previous_time = None
            self.download_label.text = "0.0 B/s"
            self.upload_label.text = "0.0 B/s"

            if status is None:
                self.status_label.text = "Мониторинг остановлен"

        if status is not None:
            self.status_label.text = status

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
    # Переключение мониторинга
    # ========================================================

    def toggle_monitoring(self, instance):

        if self.monitoring:
            self.stop_monitoring(instance)
        else:
            self.start_monitoring(instance)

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

            self.set_monitoring_state(
                True,
                status="Мониторинг запущен"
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
                self.set_monitoring_state(
                    False,
                    status="Мониторинг остановлен"
                )

            else:
                self.set_monitoring_state(
                    False,
                    status="Фоновая служба не запущена"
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

        if platform == "android":
            # Служба могла продолжать работу или остановиться,
            # пока экран приложения был свёрнут.
            self.previous_time = None
            self.sync_monitoring_state()


# ============================================================
# Точка входа в приложение
# ============================================================

if __name__ == "__main__":

    # Создаём экземпляр приложения и запускаем его.
    NetSpeedApp().run()

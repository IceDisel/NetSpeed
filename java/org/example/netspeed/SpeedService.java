// ============================================================
// Пакет, в котором находится наша служба.
// Должен соответствовать указанному в Python имени класса.
// ============================================================

package org.example.netspeed;


// ============================================================
// Импорт системных классов Android
// ============================================================

import android.app.Service;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;

import android.content.Intent;
import android.content.pm.ServiceInfo;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.graphics.drawable.Icon;

import android.net.TrafficStats;

import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.SystemClock;

import java.util.Locale;


// ============================================================
// Основной класс фоновой службы
// ============================================================

public class SpeedService extends Service {

    // Уникальное имя канала уведомлений.
    private static final String CHANNEL_ID =
            "netspeed_monitor_priority";

    // Уникальный идентификатор уведомления.
    private static final int NOTIFICATION_ID = 1001;

    // Интервал обновления скорости в миллисекундах.
    // 1000 миллисекунд = 1 секунда.
    private static final long UPDATE_INTERVAL = 1000L;

    // Системный менеджер уведомлений.
    private NotificationManager notificationManager;

    // Обработчик периодических задач.
    private Handler handler;

    // Предыдущее значение принятых байтов.
    private long previousRx;

    // Предыдущее значение переданных байтов.
    private long previousTx;

    // Время предыдущего измерения.
    private long previousTime;

    // Показывает, запущено ли обновление.
    private boolean running = false;


    // ========================================================
    // Создание службы
    // ========================================================

    @Override
    public void onCreate() {

        // Вызываем стандартную реализацию Android.
        super.onCreate();

        // Получаем системный сервис уведомлений.
        notificationManager =
                (NotificationManager)
                        getSystemService(NOTIFICATION_SERVICE);

        // Создаём обработчик задач.
        handler = new Handler(Looper.getMainLooper());

        // Регистрируем канал уведомлений.
        createNotificationChannel();
    }


    // ========================================================
    // Создание канала уведомлений
    // ========================================================

    private void createNotificationChannel() {

        // Каналы уведомлений появились в Android 8.
        if (Build.VERSION.SDK_INT >= 26) {

            NotificationChannel channel =
                    new NotificationChannel(

                            // Уникальный идентификатор.
                            CHANNEL_ID,

                            // Название в настройках Android.
                            "Скорость интернета",

                            // Высокая важность повышает приоритет
                            // постоянного индикатора в интерфейсе Android.
                            NotificationManager.IMPORTANCE_HIGH
                    );

            // Описание канала.
            channel.setDescription(
                    "Отображение текущей скорости сети"
            );

            // Отключаем звуковые уведомления.
            channel.setSound(null, null);

            // Отключаем вибрацию.
            channel.enableVibration(false);

            // Отключаем световой индикатор.
            channel.enableLights(false);

            // Не отображаем счётчик на значке приложения.
            channel.setShowBadge(false);

            // Регистрируем канал в Android.
            notificationManager.createNotificationChannel(
                    channel
            );
        }
    }


    // ========================================================
    // Запуск службы
    // ========================================================

    @Override
    public int onStartCommand(
            Intent intent,
            int flags,
            int startId
    ) {

        // Если служба уже выполняется,
        // не создаём второй цикл обновления.
        if (running) {

            return START_STICKY;
        }

        // Получаем начальные значения счётчиков.
        previousRx = TrafficStats.getTotalRxBytes();

        previousTx = TrafficStats.getTotalTxBytes();

        // Получаем время с момента запуска устройства.
        previousTime = SystemClock.elapsedRealtime();

        // Создаём первое уведомление.
        Notification notification =
                buildNotification(0, 0, true);

        // Android 14 и новее требуют указать тип службы.
        if (Build.VERSION.SDK_INT >= 34) {

            startForeground(
                    NOTIFICATION_ID,
                    notification,
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE
            );

        } else {

            // Для предыдущих версий Android.
            startForeground(
                    NOTIFICATION_ID,
                    notification
            );
        }

        // Отмечаем, что служба запущена.
        running = true;

        // Планируем первое обновление скорости.
        handler.postDelayed(
                updateRunnable,
                UPDATE_INTERVAL
        );

        // Просим Android восстановить службу,
        // если система завершит её из-за нехватки памяти.
        return START_STICKY;
    }


    // ========================================================
    // Периодическая задача обновления скорости
    // ========================================================

    private final Runnable updateRunnable =
            new Runnable() {

        @Override
        public void run() {

            // Если служба остановлена,
            // дальнейшая работа не требуется.
            if (!running) {

                return;
            }

            // Получаем количество принятых байтов.
            long currentRx =
                    TrafficStats.getTotalRxBytes();

            // Получаем количество отправленных байтов.
            long currentTx =
                    TrafficStats.getTotalTxBytes();

            // Получаем текущее время.
            long currentTime =
                    SystemClock.elapsedRealtime();

            // Вычисляем прошедшее время.
            // Android возвращает миллисекунды.
            double elapsed =
                    (currentTime - previousTime) / 1000.0;

            // Начальные значения скорости.
            double downloadSpeed = 0;

            double uploadSpeed = 0;

            // Проверяем доступность системных счётчиков.
            boolean supported =
                    currentRx >= 0 && currentTx >= 0;

            // Проверяем корректность данных.
            if (supported
                    && previousRx >= 0
                    && previousTx >= 0
                    && elapsed > 0) {

                // Рассчитываем входящую скорость.
                downloadSpeed =
                        (currentRx - previousRx) / elapsed;

                // Рассчитываем исходящую скорость.
                uploadSpeed =
                        (currentTx - previousTx) / elapsed;

                // Защита от отрицательных значений
                // при сбросе системных счётчиков.
                downloadSpeed =
                        Math.max(0, downloadSpeed);

                uploadSpeed =
                        Math.max(0, uploadSpeed);
            }

            // Запоминаем текущие значения.
            previousRx = currentRx;

            previousTx = currentTx;

            previousTime = currentTime;

            // Создаём обновлённое уведомление.
            Notification notification =
                    buildNotification(
                            downloadSpeed,
                            uploadSpeed,
                            supported
                    );

            // Обновляем существующее уведомление.
            // Новое уведомление не создаётся, поскольку
            // идентификатор NOTIFICATION_ID остаётся прежним.
            notificationManager.notify(
                    NOTIFICATION_ID,
                    notification
            );

            // Планируем следующее обновление.
            handler.postDelayed(
                    this,
                    UPDATE_INTERVAL
            );
        }
    };


    // ========================================================
    // Форматирование скорости для шторки уведомлений
    // ========================================================

    private String formatSpeed(double speed) {

        // Список единиц измерения.
        String[] units = {

                "B/s",
                "KB/s",
                "MB/s",
                "GB/s"
        };

        // Индекс используемой единицы измерения.
        int unitIndex = 0;

        // Пока значение больше 1024,
        // переходим к следующей единице.
        while (speed >= 1024
                && unitIndex < units.length - 1) {

            speed /= 1024;

            unitIndex++;
        }

        // Возвращаем строку с одним знаком после запятой.
        return String.format(
                Locale.US,
                "%.1f %s",
                speed,
                units[unitIndex]
        );
    }


    // ========================================================
    // Создание динамического значка скорости
    // ========================================================

    private Icon createSpeedIcon(
            double speed,
            boolean supported
    ) {

        // Размер исходного изображения в пикселях.
        // Android самостоятельно уменьшит его
        // до размера системного значка.
        int size = 96;

        // Создаём картинку с прозрачным фоном.
        Bitmap bitmap = Bitmap.createBitmap(
                size,
                size,
                Bitmap.Config.ARGB_8888
        );

        // Создаём холст для рисования.
        Canvas canvas = new Canvas(bitmap);

        // Создаём инструмент рисования.
        Paint paint =
                new Paint(Paint.ANTI_ALIAS_FLAG);

        // Значок должен быть одноцветным.
        // Android самостоятельно выберет итоговый цвет.
        paint.setColor(Color.WHITE);

        // Включаем жирный шрифт.
        paint.setTypeface(
                Typeface.DEFAULT_BOLD
        );

        // Выравниваем текст по центру.
        paint.setTextAlign(
                Paint.Align.CENTER
        );

        // Короткие единицы измерения для значка.
        String[] units = {

                "B/s",
                "K/s",
                "M/s",
                "G/s"
        };

        int unitIndex = 0;

        // Преобразуем скорость.
        while (speed >= 1024
                && unitIndex < units.length - 1) {

            speed /= 1024;

            unitIndex++;
        }

        // Строка с числом скорости.
        String value;

        // Строка с единицами измерения.
        String unit = units[unitIndex];

        if (!supported) {

            value = "--";
            unit = "";

        } else if (speed >= 1000
                && unitIndex < units.length - 1) {

            // Не допускаем слишком длинных чисел.
            speed /= 1024;

            unitIndex++;

            unit = units[unitIndex];

            value = String.format(
                    Locale.US,
                    "%.1f",
                    speed
            );

        } else if (speed >= 10) {

            // Для значений от 10 отображаем целое число.
            value = String.format(
                    Locale.US,
                    "%.0f",
                    speed
            );

        } else if (speed >= 1) {

            // Для небольших значений оставляем
            // один знак после запятой.
            value = String.format(
                    Locale.US,
                    "%.1f",
                    speed
            );

        } else {

            value = "0";
        }

        // Начальный размер шрифта числа.
        paint.setTextSize(52);

        // Определяем ширину текста.
        float textWidth = paint.measureText(value);

        // Если число не помещается,
        // автоматически уменьшаем шрифт.
        if (textWidth > 92) {

            paint.setTextSize(
                    52 * 92 / textWidth
            );
        }

        // Рисуем число в верхней части значка.
        canvas.drawText(
                value,
                size / 2f,
                46,
                paint
        );

        // Устанавливаем шрифт для единиц измерения.
        paint.setTextSize(36);

        // Рисуем единицы измерения в нижней части.
        canvas.drawText(
                unit,
                size / 2f,
                84,
                paint
        );

        // Преобразуем готовую картинку
        // в системный значок Android.
        return Icon.createWithBitmap(bitmap);
    }


    // ========================================================
    // Создание уведомления
    // ========================================================

    private Notification buildNotification(
            double downloadSpeed,
            double uploadSpeed,
            boolean supported
    ) {

        // Формируем текст скорости.
        String speedText;

        if (supported) {

            speedText =
                    "↓ " + formatSpeed(downloadSpeed)
                    + "     ↑ " + formatSpeed(uploadSpeed);

        } else {

            speedText =
                    "Счётчики трафика недоступны";
        }

        // Создаём объект конструктора уведомления.
        Notification.Builder builder =
                new Notification.Builder(
                        this,
                        CHANNEL_ID
                );

        // Указываем заголовок уведомления.
        builder.setContentTitle(speedText);

        // Указываем дополнительный текст.
        builder.setContentText(
                "Мониторинг скорости сети"
        );

        // Устанавливаем динамический значок.
        // В строке состояния отображаем скорость загрузки.
        builder.setSmallIcon(
                createSpeedIcon(
                        downloadSpeed,
                        supported
                )
        );

        // Постоянное уведомление службы.
        builder.setOngoing(true);

        // Не показываем время создания уведомления.
        builder.setShowWhen(false);

        // Не воспроизводим повторные оповещения
        // при обновлении скорости.
        builder.setOnlyAlertOnce(true);

        // Тип уведомления — системная служба.
        builder.setCategory(
                Notification.CATEGORY_SERVICE
        );

        // На Android 12 и новее просим систему
        // не откладывать отображение уведомления.
        if (Build.VERSION.SDK_INT >= 31) {

            builder.setForegroundServiceBehavior(
                    Notification.FOREGROUND_SERVICE_IMMEDIATE
            );
        }

        // Получаем Intent для открытия приложения.
        Intent launchIntent =
                getPackageManager()
                        .getLaunchIntentForPackage(
                                getPackageName()
                        );

        // Проверяем, что приложение можно открыть.
        if (launchIntent != null) {

            // Если приложение уже открыто,
            // стараемся использовать существующую Activity.
            launchIntent.addFlags(
                    Intent.FLAG_ACTIVITY_SINGLE_TOP
                    | Intent.FLAG_ACTIVITY_CLEAR_TOP
            );

            // Создаём действие при нажатии на уведомление.
            PendingIntent pendingIntent =
                    PendingIntent.getActivity(
                            this,
                            0,
                            launchIntent,
                            PendingIntent.FLAG_UPDATE_CURRENT
                            | PendingIntent.FLAG_IMMUTABLE
                    );

            // Устанавливаем действие.
            builder.setContentIntent(pendingIntent);
        }

        // Возвращаем готовое уведомление.
        return builder.build();
    }


    // ========================================================
    // Остановка службы
    // ========================================================

    @Override
    public void onDestroy() {

        // Останавливаем цикл обновления.
        running = false;

        // Удаляем запланированные задачи.
        if (handler != null) {

            handler.removeCallbacks(updateRunnable);
        }

        // Удаляем уведомление фоновой службы.
        stopForeground(
                STOP_FOREGROUND_REMOVE
        );

        // Вызываем стандартный метод Android.
        super.onDestroy();
    }


    // ========================================================
    // Привязка к службе
    // ========================================================

    @Override
    public IBinder onBind(Intent intent) {

        // В данном приложении привязка не используется.
        return null;
    }
}

import cv2
import numpy as np
import pyfakewebcam
from math import *

# Callback-Funktion für die Trackbar (muss existieren, auch wenn sie nichts tut)
def nothing(x):
    pass

TITLE0 = "Eingangsbild"
TITLE1 = "Gefiltertes Bild Live"
TITLE2 = "Virtual Cam Preview"

# Welche filter werden verwendet?
BRIGHTNESS_CONTRAST = 1
WIGGLE = 2
WHIRL = 4
MODUS = 6 #WIGGLE + BRIGHTNESS_CONTRAST

# Kamera öffnen (0 = erste Kamera)
cap = cv2.VideoCapture(2)

# Virtuelle Kamera initialisieren (achte auf richtige /dev/videoX-Nummer!)
fake = pyfakewebcam.FakeWebcam('/dev/video10', 640, 480)

# Fenster für Anzeige
#cv2.namedWindow(TITLE0)
cv2.namedWindow(TITLE1)  # mit slidern
#cv2.namedWindow(TITLE2)

# Trackbars für Helligkeit und Kontrast
if MODUS & 1 == 1:
    cv2.createTrackbar("Brightness", TITLE1, 50, 100, nothing)
    cv2.createTrackbar("Contrast", TITLE1, 50, 100, nothing)
if MODUS & 2 == 2:
    cv2.createTrackbar("Wiggle X Amp", TITLE1, 20, 100, nothing)
    cv2.createTrackbar("Wiggle X Freq", TITLE1, 20, 100, nothing)
    cv2.createTrackbar("Wiggle Y Amp", TITLE1, 20, 100, nothing)
    cv2.createTrackbar("Wiggle Y Freq", TITLE1, 20, 100, nothing)
if MODUS & 4 == 4:
    cv2.createTrackbar("Whirl", TITLE1, 50, 100, nothing)

# init global stuff
oldValues = {}
map_x_wiggle = np.zeros((1,1), dtype=np.float32)
map_y_wiggle = np.zeros((1,1), dtype=np.float32)
map_x_whirl = np.zeros((1,1), dtype=np.float32)
map_y_whirl = np.zeros((1,1), dtype=np.float32)


def getValues():
    # Werte von Trackbars lesen
    values = {}
    if MODUS & 1 == 1:
        values['brightness'] = cv2.getTrackbarPos("Brightness", TITLE1) - 50
        values['contrast'] = cv2.getTrackbarPos("Contrast", TITLE1) / 50.0  # Faktor 0..2
    if MODUS & 2 == 2:
        values['xAmp'] = cv2.getTrackbarPos("Wiggle X Amp", TITLE1)
        values['xFreq'] = 10 / pow(10, (cv2.getTrackbarPos("Wiggle X Freq", TITLE1) / 50) - 1.5)
        values['yAmp'] = cv2.getTrackbarPos("Wiggle Y Amp", TITLE1)
        values['yFreq'] = 10 / pow(10, (cv2.getTrackbarPos("Wiggle Y Freq", TITLE1) / 50) - 1.5)
    if MODUS & 4 == 4:
        values['whirl'] = cv2.getTrackbarPos("Whirl", TITLE1) - 50
    return values


def calculateCoordinates(values):
    global oldValues, map_x_wiggle, map_y_wiggle, map_x_whirl, map_y_whirl
    somethingChanged = any([
        oldValues.get(key) != values.get(key)
        for key in ['xFreq', 'xAmp', 'yFreq', 'yAmp', 'whirl']
    ])
    if not somethingChanged: return
    # read one frame and prepare transform arrays
    ret, frame = cap.read()
    if ret:
        oldValues = values
        h, w = frame.shape[:2]
        # Mapping-Koordinaten erzeugen
        if MODUS & 2 == 2:
            map_x_wiggle = np.zeros((h, w), dtype=np.float32)
            map_y_wiggle = np.zeros((h, w), dtype=np.float32)
            for y in range(h):
                for x in range(w):
                    map_x_wiggle[y, x] = (x + values['xAmp'] * np.sin(2 * np.pi * y / values['xFreq'])) % w
                    map_y_wiggle[y, x] = (y + values['yAmp'] * np.sin(2 * np.pi * x / values['yFreq'])) % h
                    #map_x_wiggle = np.max(np.min(w-1, map_x_wiggle), 1)
        if MODUS & 4 == 4:
            map_x_whirl = np.zeros((h, w), dtype=np.float32)
            map_y_whirl = np.zeros((h, w), dtype=np.float32)
            cx, cy = w // 2, h // 2
            rmax = sqrt(cx * cx + cy * cy)
            strength = values['whirl'] / 10.0  # Stellschraube für Effektstärke
            for y in range(h):
                for x in range(w):
                    dx = x - cx
                    dy = y - cy
                    r = sqrt(dx * dx + dy * dy)
                    theta = atan2(dy, dx)
                    # Winkelverzerrung je nach Abstand vom Zentrum
                    factor = (1 - r / rmax)
                    theta_new = theta + strength * factor
                    x_new = cx + r * cos(theta_new)
                    y_new = cy + r * sin(theta_new)
                    map_x_whirl[y, x] = (x_new % w)
                    map_y_whirl[y, x] = (y_new % h)

while True:
    values = getValues()
    calculateCoordinates(values)

    ret, frame = cap.read()
    if not ret:
        break

    # Anzeige input
    #cv2.imshow(TITLE0, frame)

    filtered = frame
    if MODUS & 1 == 1:
        # Bild bearbeiten: Kontrast & Helligkeit
        filtered = cv2.convertScaleAbs(filtered, alpha=values['contrast'], beta=values['brightness'])
    if MODUS & 2 == 2:
        # Wiggle effekt
        filtered = cv2.remap(filtered, map_x_wiggle, map_y_wiggle, interpolation=cv2.INTER_LINEAR)
    if MODUS & 4 == 4:
        # Whirl effekt
        filtered = cv2.remap(filtered, map_x_whirl, map_y_whirl, interpolation=cv2.INTER_LINEAR)

    # Anzeige gefiltert
    cv2.imshow(TITLE1, filtered)

    # Zur webcam schicken:
    output = cv2.cvtColor(filtered, cv2.COLOR_BGR2RGB)  # pyfakewebcam erwartet RGB
    # Bild ins virtuelle Device schreiben
    fake.schedule_frame(output)

    # Zum Debuggen Cam-Bild auch lokal anzeigen
    #cv2.imshow(TITLE2, cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))

    # Warten auf Taste (q = Beenden)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()


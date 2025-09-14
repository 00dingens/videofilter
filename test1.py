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
MODUS = 2

# Kamera öffnen (0 = erste Kamera)
cap = cv2.VideoCapture(2)

# Virtuelle Kamera initialisieren (achte auf richtige /dev/videoX-Nummer!)
fake = pyfakewebcam.FakeWebcam('/dev/video10', 640, 480)

# Fenster für Anzeige
#cv2.namedWindow(TITLE0)
cv2.namedWindow(TITLE1)  # mit slidern
#cv2.namedWindow(TITLE2)

# Trackbars für Helligkeit und Kontrast
cv2.createTrackbar("Brightness", TITLE1, 50, 100, nothing)  # Start: 50
cv2.createTrackbar("Contrast", TITLE1, 50, 100, nothing)    # Start: 50
cv2.createTrackbar("Wiggle X Amp", TITLE1, 20, 100, nothing)    # Start: 50
cv2.createTrackbar("Wiggle X Freq", TITLE1, 20, 100, nothing)    # Start: 50
cv2.createTrackbar("Wiggle Y Amp", TITLE1, 20, 100, nothing)    # Start: 50
cv2.createTrackbar("Wiggle Y Freq", TITLE1, 20, 100, nothing)    # Start: 50

def getValues():
    # Werte von Trackbars lesen
    return {
        'brightness': cv2.getTrackbarPos("Brightness", TITLE1) - 50,
        'contrast': cv2.getTrackbarPos("Contrast", TITLE1) / 50.0,  # Faktor 0..2
        'xAmp': cv2.getTrackbarPos("Wiggle X Amp", TITLE1),  # Faktor 0..2
        'xFreq': 10 / pow(10, (cv2.getTrackbarPos("Wiggle X Freq", TITLE1) / 50) - 1.5),
        'yAmp': cv2.getTrackbarPos("Wiggle Y Amp", TITLE1),  # Faktor 0..2
        'yFreq': 10 / pow(10, (cv2.getTrackbarPos("Wiggle Y Freq", TITLE1) / 50) - 1.5),
    }

oldWiggleValues = {
    'xFreq': -1, 'xAmp': -1,
    'yFreq': -1, 'yAmp': -1,
}
map_x = np.zeros((1,1), dtype=np.float32)
map_y = np.zeros((1,1), dtype=np.float32)

def calculateCoordinates(values):
    global oldWiggleValues, map_x, map_y
    somethingChanged = any([
        oldWiggleValues[key] != values[key]
        for key in ['xFreq', 'xAmp', 'yFreq', 'yAmp']
    ])
    if not somethingChanged: return
    # read one frame and prepare transform arrays
    ret, frame = cap.read()
    if ret:
        oldWiggleValues = values
        h, w = frame.shape[:2]
        # Mapping-Koordinaten erzeugen
        map_x = np.zeros((h, w), dtype=np.float32)
        map_y = np.zeros((h, w), dtype=np.float32)
        for y in range(h):
            for x in range(w):
                map_x[y, x] = x + values['xAmp'] * np.sin(2 * np.pi * y / values['xFreq'])  # Verzerrung X
                map_y[y, x] = y + values['yAmp'] * np.sin(2 * np.pi * x / values['yFreq'])  # Verzerrung Y


while True:
    ret, frame = cap.read()
    if not ret:
        break

    values = getValues()

    # Anzeige input
    #cv2.imshow(TITLE0, frame)

    match MODUS:
        case 1:
            # Bild bearbeiten: Kontrast & Helligkeit
            filtered = cv2.convertScaleAbs(frame, alpha=values['contrast'], beta=values['brightness'])
        case 2:
            calculateCoordinates(values)
            filtered = cv2.remap(frame, map_x, map_y, interpolation=cv2.INTER_LINEAR)
        case _:
            filtered = frame

    # Anzeige gefiltert
    cv2.imshow(TITLE1, filtered)

    # Zur webcam schicken:
    frame = cv2.cvtColor(filtered, cv2.COLOR_BGR2RGB)  # pyfakewebcam erwartet RGB
    # Bild ins virtuelle Device schreiben
    fake.schedule_frame(frame)

    # Zum Debuggen Cam-Bild auch lokal anzeigen
    #cv2.imshow(TITLE2, cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))

    # Warten auf Taste (q = Beenden)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()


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
MANDEL = 8
MODUS = MANDEL + WHIRL + WIGGLE + BRIGHTNESS_CONTRAST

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
    cv2.createTrackbar("Wiggle X Amp", TITLE1, 0, 100, nothing)
    cv2.createTrackbar("Wiggle X Freq", TITLE1, 20, 100, nothing)
    cv2.createTrackbar("Wiggle Y Amp", TITLE1, 0, 100, nothing)
    cv2.createTrackbar("Wiggle Y Freq", TITLE1, 20, 100, nothing)
if MODUS & 4 == 4:
    cv2.createTrackbar("Whirl", TITLE1, 50, 100, nothing)
if MODUS & 8 == 8:
    cv2.createTrackbar("Mandel", TITLE1, 8, 8, nothing)
    cv2.createTrackbar("Mandel P1", TITLE1, 9, 100, nothing)
    cv2.createTrackbar("Mandel Iter", TITLE1, 5, 10, nothing)
    cv2.createTrackbar("Mandel X", TITLE1, 397, 900, nothing)
    cv2.createTrackbar("Mandel Y", TITLE1, 739, 900, nothing)

# init global stuff
oldValues = {}
map_x_wiggle = np.zeros((1,1), dtype=np.float32)
map_y_wiggle = np.zeros((1,1), dtype=np.float32)
map_x_whirl = np.zeros((1,1), dtype=np.float32)
map_y_whirl = np.zeros((1,1), dtype=np.float32)
map_x_mandel = np.zeros((1,1), dtype=np.float32)
map_y_mandel = np.zeros((1,1), dtype=np.float32)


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
    if MODUS & 8 == 8:
        values['mandel'] = cv2.getTrackbarPos("Mandel", TITLE1)
        values['mandelP1'] = (cv2.getTrackbarPos("Mandel P1", TITLE1) + 1) / 100.0
        values['mandelIter'] = cv2.getTrackbarPos("Mandel Iter", TITLE1) + 1
        values['mandelX'] = cv2.getTrackbarPos("Mandel X", TITLE1) / 300.0 - 2
        values['mandelY'] = cv2.getTrackbarPos("Mandel Y", TITLE1) / 300.0 - 2
    return values



def make_wiggle_map(h, w, args):
    y, x = np.indices((h, w), dtype=np.float32)
    map_x = (x + args['xAmp'] * np.sin(2 * np.pi * y / args['xFreq'])) % w
    map_y = (y + args['yAmp'] * np.sin(2 * np.pi * x / args['yFreq'])) % h
    return map_x.astype(np.float32), map_y.astype(np.float32)

def make_whirl_map(h, w, args):
    strength = args['whirl'] / 10.0  # z. B. Trackbar 0–100 → 0.0–10.0
    cx, cy = w // 2, h // 2
    rmax = np.sqrt(cx**2 + cy**2)
    # Koordinatengitter erzeugen
    y, x = np.indices((h, w), dtype=np.float32)
    dx = x - cx
    dy = y - cy
    r = np.sqrt(dx**2 + dy**2)
    theta = np.arctan2(dy, dx)
    # Winkeländerung abhängig vom Radius
    factor = (1 - r / rmax)
    theta_new = theta + strength * factor
    # Zurückrechnen in kartesische Koordinaten
    map_x = cx + r * np.cos(theta_new)
    map_y = cy + r * np.sin(theta_new)
    return map_x.astype(np.float32), map_y.astype(np.float32)


def make_mandel_map(h, w, args):
    variant = args['mandel']
    p1 = args['mandelP1']
    mx = args['mandelX']
    my = args['mandelY']
    iter = args['mandelIter']
    y, x = np.indices((h, w), dtype=np.float32)
    cx, cy = w // 2, h // 2
    r_factor =  10.0 * p1 / cx
    dx = (x - cx) * r_factor
    dy = (y - cy) * r_factor
    r = np.sqrt((dx**2 + dy**2))
    theta = np.arctan2(dy, dx)
    # default:
    theta_new = theta
    r_new = r
    match variant:
        case 0:
            #nothing
            pass
        case 1:
            #bulb
            r_new = np.pow(r, 2)
        case 2:
            #suck
            r_new = np.sqrt(r)
        case 3:
            #double/mirror
            theta_new = theta * 2
        case 4:
            # square
            r_new = np.sqrt(r)
            theta_new = theta / 2
        case 5:
            #root
            r_new = np.pow(r, 2)
            theta_new = theta * 2
        case 6:
            #double root
            r_1 = np.pow(r, 2)
            theta_1 = theta * 2
            r_new = np.pow(r_1, 2)
            theta_new = theta_1 * 2
        case 7:
            #tripple root
            r_1 = np.pow(r, 2)
            theta_1 = theta * 2
            r_2 = np.pow(r_1, 2)
            theta_2 = theta_1 * 2
            r_new = np.pow(r_2, 2)
            theta_new = theta_2 * 2
        case 8:
            print([mx,my])
            for i in range(iter):
                r = np.sqrt((dx ** 2 + dy ** 2))
                theta = np.arctan2(dy, dx)
                r_new = np.pow(r,2)
                theta_new = theta * 2
                dx = r_new * np.cos(theta_new) + mx
                dy = r_new * np.sin(theta_new) + my
        case _:
            pass
    map_x = cx + (r_new / r_factor) * np.cos(theta_new)
    map_y = cy + (r_new / r_factor) * np.sin(theta_new)
    return map_x.astype(np.float32), map_y.astype(np.float32)


def calculateCoordinates(values):
    global oldValues, map_x_wiggle, map_y_wiggle
    global map_x_whirl, map_y_whirl
    global map_x_mandel, map_y_mandel
    somethingChanged = any([
        oldValues.get(key) != values.get(key)
        for key in [
            'xFreq', 'xAmp', 'yFreq', 'yAmp', 'whirl',
            'mandel', 'mandelP1', 'mandelIter', 'mandelX', 'mandelY']
    ])
    if not somethingChanged: return
    # read one frame and prepare transform arrays
    ret, frame = cap.read()
    if ret:
        oldValues = values
        h, w = frame.shape[:2]
        # Mapping-Koordinaten erzeugen
        if MODUS & 2 == 2:
            map_x_wiggle, map_y_wiggle = make_wiggle_map(h, w, values)
        if MODUS & 4 == 4:
            map_x_whirl, map_y_whirl = make_whirl_map(h, w, values)
        if MODUS & 8 == 8:
            map_x_mandel, map_y_mandel = make_mandel_map(h, w, values)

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
        filtered = cv2.remap(filtered, map_x_whirl, map_y_whirl, interpolation=cv2.INTER_LINEAR)
    if MODUS & 8 == 8:
        filtered = cv2.remap(filtered, map_x_mandel, map_y_mandel, interpolation=cv2.INTER_LINEAR)

    # Anzeige gefiltert
    cv2.imshow(TITLE1, filtered)

    # Zur webcam schicken:
    output = cv2.cvtColor(filtered, cv2.COLOR_BGR2RGB)  # pyfakewebcam erwartet RGB
    # Bild ins virtuelle Device schreiben
    fake.schedule_frame(output)

    # Zum Debuggen Cam-Bild auch lokal anzeigen
    #cv2.imshow(TITLE2, cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))


    key = cv2.waitKey(1) & 0xFF
    if key == ord('r'):
        cv2.setTrackbarPos("Brightness", TITLE1, 50)
        cv2.setTrackbarPos("Contrast", TITLE1, 50)
        cv2.setTrackbarPos("Wiggle X Amp", TITLE1, 0)
        cv2.setTrackbarPos("Wiggle X Freq", TITLE1, 20)
        cv2.setTrackbarPos("Wiggle Y Amp", TITLE1, 0)
        cv2.setTrackbarPos("Wiggle Y Freq", TITLE1, 20)
        cv2.setTrackbarPos("Whirl", TITLE1, 50)
        cv2.setTrackbarPos("Mandel", TITLE1, 0)
        cv2.setTrackbarPos("MandelP1", TITLE1, 11)
        cv2.setTrackbarPos("MandelIter", TITLE1, 3)
        cv2.setTrackbarPos("MandelX", TITLE1, 536)
        cv2.setTrackbarPos("MandelY", TITLE1, 803)
    if key == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()


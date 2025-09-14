import cv2
import numpy as np
import pyfakewebcam

# Callback-Funktion für die Trackbar (muss existieren, auch wenn sie nichts tut)
def nothing(x):
    pass

TITLE0 = "Eingangsbild"
TITLE1 = "Gefiltertes Bild Live"
TITLE2 = "Virtual Cam Preview"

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

def getValues():
    # Werte von Trackbars lesen
    return {
        'brightness': cv2.getTrackbarPos("Brightness", TITLE1) - 50,
        'contrast': cv2.getTrackbarPos("Contrast", TITLE1) / 50.0  # Faktor 0..2
    }


while True:
    ret, frame = cap.read()
    if not ret:
        break

    values = getValues()

    # Anzeige input
    #cv2.imshow(TITLE0, frame)

    # Bild bearbeiten: Kontrast & Helligkeit
    frame = cv2.convertScaleAbs(frame, alpha=values['contrast'], beta=values['brightness'])

    # Anzeige gefiltert
    cv2.imshow(TITLE1, frame)

    # Zur webcam schicken:
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)  # pyfakewebcam erwartet RGB
    # Bild ins virtuelle Device schreiben
    fake.schedule_frame(frame)

    # Zum Debuggen Cam-Bild auch lokal anzeigen
    #cv2.imshow(TITLE2, cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))

    # Warten auf Taste (q = Beenden)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()


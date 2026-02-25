import cv2

def test_camera_initialization():
    print("Attempting to open camera...")

    # Try common indices and backends
    for i in range(10):  # Test indices from 0 to 9
        print(f"Trying camera index {i} with default backend...")
        cap = cv2.VideoCapture(i)

        if not cap.isOpened():
            print(f"Failed to open camera index {i} with default backend. Trying CAP_MSMF backend...")
            cap.release() # Release previous failed attempt
            cap = cv2.VideoCapture(i, cv2.CAP_MSMF) # Try with MSMF backend

        if cap.isOpened():
            print(f"Successfully opened camera at index {i}!")
            return cap
        else:
            print(f"Failed to open camera at index {i} even with CAP_MSMF backend.")
            cap.release()

    print("Could not open any camera. Please check your camera drivers, privacy settings, and if another application is using the camera.")
    return None

def main():
    cap = test_camera_initialization()

    if cap is None:
        return

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            break

        cv2.imshow('Camera Feed', frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()

# Patient Label Printing API

The Patient Label Printing API is a Flask-based application designed to generate and print patient labels for medical use. It creates labels with patient details (ID, name, and age) using a TSPL-compatible printer. The API supports printing labels for a single patient or a batch of patients, with configurable label dimensions, fonts, and layout. The application uses the `win32print` library for Windows printer communication and PIL (Pillow) for image generation.

## Features

- **List Printers**: Retrieve a list of available Windows printers.
- **Print Labels**: Generate and print patient labels with customizable text (patient ID, full name, age).
- **Batch Printing**: Support for printing multiple patient labels in a single API request.
- **Configurable Layout**: Adjustable label dimensions, margins, fonts, and alignment.
- **TSPL Support**: Generates TSPL commands for thermal label printers.
- **Cross-Origin Support**: Enabled via Flask-CORS for integration with web frontends.

## Project Structure

```
PatientLabelPrinting/
├── app.py              [Main Flask application script]
├── README.md           [This documentation file]
└── requirements.txt    [List of Python dependencies]
```

## Prerequisites

- **Python 3.8+**: Required to run the Flask application.
- **Windows OS**: The `win32print` library is Windows-specific.
- **TSPL-Compatible Printer**: A thermal label printer that supports TSPL commands.
- **Fonts**: The `arial.ttf` font file must be available on the system (or a fallback font will be used).

## Setup Instructions

1. **Clone the Repository**:
   ```bash
   git clone <repository-url>
   cd PatientLabelPrinting
   ```

2. **Create a Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**:
   Create a `requirements.txt` file with the following content:
   ```
   flask==2.0.1
   flask-cors==3.0.10
   pillow==9.5.0
   pywin32==304
   ```
   Then install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Application**:
   ```bash
   python app.py
   ```
   The API will start on `http://localhost:38475`. You will see a message:
   ```
   ==================================================
   Patient Label Printing Program (V1)
   Flask API Server Mode
   ==================================================
   Listening on port 38475
   ```

## API Endpoints

### 1. GET /printers
- **Description**: Retrieve a list of available Windows printers.
- **Response**:
  ```json
  {
    "printers": ["PrinterName1", "PrinterName2", ...]
  }
  ```
- **Status Codes**:
  - `200 OK`: Successfully retrieved the list of printers.

### 2. POST /print_label
- **Description**: Print a label for a single patient or a batch of patients.
- **Request Body (Single Patient)**:
  ```json
  {
    "id_jour": "12345",
    "nom": "John",
    "prenom": "Doe",
    "age": 30,
    "printer_name": "PrinterName",
    "copies": 1
  }
  ```
- **Request Body (Batch of Patients)**:
  ```json
  [
    {
      "id_jour": "12345",
      "nom": "John",
      "prenom": "Doe",
      "age": 30,
      "printer_name": "PrinterName",
      "copies": 1
    },
    {
      "id_jour": "67890",
      "nom": "Jane",
      "prenom": "Smith",
      "age": 25,
      "printer_name": "PrinterName",
      "copies": 2
    }
  ]
  ```
- **Response (Single Patient)**:
  ```json
  {
    "status": "Printed"
  }
  ```
  or
  ```json
  {
    "error": "Printer failed"
  }
  ```
- **Response (Batch of Patients)**:
  ```json
  [
    {
      "status": "Printed",
      "patient": { ... }
    },
    {
      "error": "Missing fields",
      "patient": { ... }
    }
  ]
  ```
- **Status Codes**:
  - `200 OK`: Labels printed successfully or batch processed (may include partial errors).
  - `400 Bad Request`: Missing required fields in the request.
  - `500 Internal Server Error`: Unexpected error during processing.

## Configuration

The `app.py` script includes a `CONFIG` dictionary with the following settings:

- **Server**:
  - `port`: The port on which the Flask server runs (default: `38475`).
- **Label**:
  - `width_mm`: Label width in millimeters (default: `40`).
  - `height_mm`: Label height in millimeters (default: `20`).
  - `gap_mm`: Gap between labels (default: `2`).
- **Image**:
  - `width_px`: Image width in pixels (default: `320`).
  - `height_px`: Image height in pixels (default: `160`).
  - `invert_colors`: Invert image colors for printing (default: `True`).
- **Layout**:
  - `margin_top`, `margin_bottom`, `margin_left`, `margin_right`: Margins in pixels (default: `6`).
  - `line_spacing`: Spacing between lines (default: `6`).
  - `align`: Text alignment (default: `left`).
- **Fonts**:
  - `small`: Font for age and ID (`arial.ttf`, size `24`).
  - `big`: Font for name (`arial.ttf`, size `30`).
- **TSPL**:
  - `direction`: Print direction (default: `1`).
  - `bitmap_x_start`, `bitmap_y_start`: Bitmap starting position (default: `0`, `0`).

Modify these settings in `app.py` to adjust label appearance or printer behavior.

## Converting to an Executable (EXE) File

To convert the `app.py` script into a standalone executable (`exe`) file without a console window, use `PyInstaller`. This is useful for distributing the application to users without requiring a Python environment.

### Prerequisites for EXE Conversion
- Install `PyInstaller`:
  ```bash
  pip install pyinstaller
  ```

### Steps to Create the EXE
1. **Navigate to the Project Directory**:
   ```bash
   cd PatientLabelPrinting
   ```

2. **Run PyInstaller with No Console Option**:
   Use the `--noconsole` flag to create an executable without a console window:
   ```bash
   pyinstaller --noconsole --onefile app.py
   ```
   - `--noconsole`: Prevents the console window from appearing when the executable runs.
   - `--onefile`: Packages the application into a single `exe` file.
   - This will generate the executable in the `dist` directory (e.g., `dist/app.exe`).

3. **Optional: Customize the Executable**:
   - To include additional files (e.g., `arial.ttf` if not available on the target system):
     ```bash
     pyinstaller --noconsole --onefile --add-data "arial.ttf;." app.py
     ```
     On Windows, use semicolons (`;`) to separate the file path and destination. For example, if `arial.ttf` is in the project directory, it will be bundled with the executable.

4. **Run the Executable**:
   - Copy the generated `app.exe` from the `dist` directory to the desired location.
   - Double-click `app.exe` to start the Flask server, which will run silently in the background.
   - Access the API at `http://localhost:38475`.

### Notes for EXE Conversion
- Ensure all dependencies (`flask`, `flask-cors`, `pillow`, `pywin32`) are installed in the virtual environment before running `PyInstaller`.
- The `--noconsole` option is ideal for GUI-based or server applications, as it prevents the console from appearing.
- If the `arial.ttf` font is not available on the target system, include it using `--add-data` to avoid font loading errors.
- The resulting `exe` file may be large due to the inclusion of Python and all dependencies.

## Contributing

1. Fork the repository.
2. Create a feature branch:
   ```bash
   git checkout -b feature/your-feature
   ```
3. Commit changes:
   ```bash
   git commit -m "Add your feature"
   ```
4. Push to the branch:
   ```bash
   git push origin feature/your-feature
   ```
5. Open a pull request.

## License

This project is licensed under the MIT License. See the `LICENSE` file for details (if applicable).

## Contact

For issues or inquiries, please contact the project maintainers or open an issue on the repository.
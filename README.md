# 🔍 Deep Search

## 📖 Overview

Deep Search is a powerful search application designed to efficiently retrieve relevant information from vast datasets using advanced algorithms. Whether you are searching through structured or unstructured data, Deep Search delivers fast and accurate results.

## ✨ Features

- 🔥 **Advanced Search Algorithms**: Uses AI-powered techniques for optimized search results.
- ⚡ **Fast Processing**: Retrieves data efficiently even from large datasets.
- 🖥️ **User-Friendly Interface**: Simple and intuitive UI for ease of use.
- 🔗 **Multi-Source Integration**: Supports data from multiple sources.
- 🎯 **Customizable Filters**: Advanced filtering options for refined searches.

## 🛠️ Installation

### 📌 Prerequisites

Ensure you have the following installed on your system:

- 🐍 Python 3.x
- 📂 Required dependencies (listed in `requirements.txt`)

### 🔽 Steps

1. Clone the repository:
   ```sh
   git clone https://github.com/nachiket624/Deep-Search-
   cd deep-search-
   ```
2. Install dependencies:
   ```sh
   pip install -r requirements.txt
   ```
3. Run the application:
   ```sh
   python main.py
   ```

## 🐳 Docker Setup

1. Copy `.env.example` to `.env` and adjust `HOST_DATA_DIR` (the host folder you want indexed/searched) if needed:
   ```sh
   cp .env.example .env
   ```
2. Build and start the stack (MySQL + PySide6 GUI + background file monitor):
   ```sh
   docker compose up --build -d
   ```
3. Open the modern GUI in your browser via noVNC at `http://localhost:6080` (or via X11 if `DISPLAY` is forwarded).

See [CHANGELOG.md](CHANGELOG.md) for architecture details and shared context.

## 💾 Download EXE

For Windows users, you can download the precompiled executable:

1. Visit the [Releases](https://github.com/nachiket624/deep-search-/releases) page.
2. Download the latest `deep-search.exe` file.
3. Run the `.exe` file to start using Deep Search without installing dependencies.

## 🚀 Usage

1. Launch the application.
2. Enter the search query in the search bar.
3. Apply filters if needed.
4. View and analyze search results.


## 🤝 Contributing

Contributions are welcome! To contribute:

1. Fork the repository.
2. Create a new branch: `git checkout -b feature-branch`
3. Commit changes: `git commit -m 'Add new feature'`
4. Push to branch: `git push origin feature-branch`
5. Open a Pull Request.

## 📜 License

This project is licensed under the MIT License. See `LICENSE` for more details.

## 📧 Contact

For any issues or feature requests, please open an issue on GitHub or contact the development team at [Nachiket Parjane](mailto\:nachiket2424@gmail.com) and [Kartik Patare](mailto\:kartikpatare1823@gmail.com).


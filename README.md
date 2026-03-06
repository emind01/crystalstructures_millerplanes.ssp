# Enhanced Crystal Structure & Miller Indices Visualizer

A professional and modular interactive 3D visualization tool for cubic crystal structures and Miller indices planes. Built with Python, matplotlib, and tkinter for educational and research purposes.

## 🌟 Key Features

### 🔬 Crystal Structures
- **Simple Cubic (SC)**: 8 corner atoms, coordination number 6
- **Body-Centered Cubic (BCC)**: 8 corner + 1 center atom, coordination number 8
- **Face-Centered Cubic (FCC)**: 8 corner + 6 face-centered atoms, coordination number 12

### 📐 Miller Indices Planes
- **Interactive plane visualization**: Real-time Miller indices adjustment
- **Common planes library**: Quick access to standard crystallographic planes
- **Plane properties**: d-spacing, intercepts, and family notation
- **Normal vectors**: Visual representation of plane orientations

### 🎨 Professional GUI
- **Modular architecture**: Clean separation of concerns
- **On-screen controls**: Intuitive buttons and input fields
- **Real-time information**: Live updates of crystallographic data
- **Professional styling**: Modern color scheme and layout

## 🏗️ Project Structure

```
solidstate/
├── main.py                 # Main application entry point
├── config.py               # Configuration and constants
├── crystal_structures.py   # Crystal structure generation
├── miller_indices.py       # Miller indices calculations
├── crystal_viewer.py       # GUI visualization component
├── requirements.txt        # Python dependencies
├── README.md              # Project documentation
└── .venv/                 # Virtual environment
```

## 🚀 Quick Start

### Installation

1. **Clone or navigate to the project:**
   ```bash
   cd /path/to/solidstate
   ```

2. **Activate virtual environment:**
   ```bash
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python main.py
   ```

### System Requirements (Arch Linux)
```bash
sudo pacman -S python-pyqt5 tk python-gobject python-cairo
```

## 🎮 User Interface

### Crystal Structure Controls
- **Structure Buttons**: Switch between Simple Cubic, BCC, and FCC
- **Structure Info Panel**: Real-time crystallographic properties
- **Visual Properties**: Coordination numbers, packing efficiency

### Miller Indices Controls  
- **h, k, l Spinboxes**: Direct input of Miller indices
- **Common Planes Buttons**: Quick selection of standard planes
- **Plane Info Panel**: d-spacing, intercepts, and descriptions

### Visualization Options
- **☑️ Show Unit Cell**: Toggle transparent unit cell cube
- **☑️ Show Coordinates**: Toggle coordinate system axes  
- **☑️ Show Miller Planes**: Toggle plane visualization
- **☑️ Show Atom Labels**: Toggle atom position labels

### Action Controls
- **🔄 Reset View**: Return to default viewing angle
- **💾 Save Image**: Export high-resolution PNG images

## 🖱️ 3D Interaction Controls

### Mouse Controls
- **Left-click + drag**: Rotate the crystal structure
- **Right-click + drag**: Zoom in/out
- **Middle-click + drag**: Pan the view
- **Scroll wheel**: Zoom in/out

### Navigation Toolbar
- **Pan**: Move the view around
- **Zoom**: Zoom to rectangle
- **Configure**: Adjust subplot parameters
- **Home**: Reset to original view

## 🔬 Educational Applications

### Crystal Structure Learning
- **Visual comparison**: Side-by-side structure analysis
- **Atomic positions**: Precise coordinate display
- **Packing efficiency**: Understanding space utilization
- **Coordination analysis**: Nearest neighbor identification

### Crystallographic Planes
- **Miller indices notation**: Standard crystallographic indexing
- **d-spacing calculations**: Inter-planar spacing analysis
- **Plane families**: Understanding crystallographic symmetry
- **Industrial relevance**: Applications in materials science

## 📊 Technical Specifications

### Supported Crystal Systems
- **Cubic systems only**: Simple, Body-centered, Face-centered
- **Lattice parameter**: Configurable (default: 3.0 Å)
- **Real-time calculation**: Dynamic property updates

### Miller Indices Range
- **h, k, l values**: -5 to +5 (configurable)
- **Common planes**: Pre-defined standard orientations
- **Plane visualization**: Real-time 3D surface rendering

### Performance Features
- **Optimized rendering**: Efficient 3D visualization
- **Modular design**: Easy maintenance and extension
- **Error handling**: Robust input validation

## 🔧 Development & Customization

### Modular Architecture
Each component has specific responsibilities:

- **`config.py`**: Centralized configuration and constants
- **`crystal_structures.py`**: Crystal lattice generation logic
- **`miller_indices.py`**: Crystallographic plane calculations  
- **`crystal_viewer.py`**: GUI components and visualization
- **`main.py`**: Application coordination and entry point

### Extending the Application
- **Add new crystal systems**: Extend `CrystalStructures` class
- **Custom plane families**: Modify `COMMON_MILLER_PLANES`
- **Enhanced visualizations**: Update drawing methods
- **Additional properties**: Extend information panels

### Configuration Options
Modify `config.py` for:
- **Colors and styling**: `ATOM_COLORS`, `GUI_COLORS`
- **Default parameters**: `DEFAULT_LATTICE_PARAMETER`
- **Display settings**: `WINDOW_SIZE`, `FIGURE_SIZE`

## 📋 Dependencies

### Core Requirements
- **Python 3.7+**: Modern Python features
- **matplotlib >= 3.5.0**: 3D plotting and visualization  
- **numpy >= 1.21.0**: Numerical computations
- **tkinter**: GUI framework (usually included with Python)
- **PyQt5 >= 5.15.0**: Enhanced GUI backend

### Optional Enhancements
- **python-cairo**: Enhanced graphics rendering
- **python-gobject**: Additional GUI features

## 🎯 Use Cases

### Educational
- **Undergraduate materials science courses**
- **Crystallography and diffraction studies**
- **Solid state physics visualization**
- **Interactive learning environments**

### Research
- **Crystal structure analysis**
- **Miller indices plane studies** 
- **Materials characterization**
- **Publication-quality visualizations**

### Professional Development
- **Clean code architecture examples**
- **GUI application development**
- **Scientific visualization techniques**
- **Python project organization**

## 🔧 Troubleshooting

### Common Issues
1. **GUI not opening**: Check DISPLAY variable and GUI packages
2. **Import errors**: Verify virtual environment activation
3. **Performance issues**: Reduce visualization complexity
4. **Backend problems**: Try different matplotlib backends

### Debug Information
Run with verbose output:
```bash
python -v main.py
```

Check environment:
```bash
echo $DISPLAY
python -c "import tkinter; tkinter._test()"
```

## 📝 License & Citation

This project is designed for educational and research purposes. When using in academic work, please cite appropriately.

---

**Built with ❤️ for crystal structure education and visualization!**
#!/usr/bin/env python3
"""
Main Application Entry Point
============================
Enhanced Crystal Structure & Miller Indices Visualizer
"""

import matplotlib
import os
import sys

# Force TkAgg backend for better GUI integration
matplotlib.use('TkAgg', force=True)

from crystal_viewer import CrystalViewer


def setup_environment():
    """Setup the application environment and check requirements."""
    print("🔬 Crystal Structure & Miller Indices Visualizer")
    print("=" * 60)
    print(f"🖥️  Display: {os.environ.get('DISPLAY', 'Not detected')}")
    print(f"🔧 Desktop: {os.environ.get('XDG_CURRENT_DESKTOP', 'Unknown')}")
    print(f"📊 Backend: {matplotlib.get_backend()}")
    print()
    
    # Check display availability
    if not os.environ.get('DISPLAY') and sys.platform.startswith('linux'):
        print("⚠️  Warning: No DISPLAY variable detected.")
        print("   If you're using SSH, try: ssh -X username@hostname")
        print("   Or set DISPLAY manually: export DISPLAY=:0")
        print()
    
    return True


def print_features():
    """Print application features and capabilities."""
    print("🌟 FEATURES:")
    print("   🔬 Three cubic crystal structures (SC, BCC, FCC)")
    print("   📐 Interactive Miller indices planes")
    print("   🎨 Enhanced GUI with on-screen controls")
    print("   🎮 3D visualization with mouse/keyboard controls")
    print("   💾 High-quality image export")
    print("   📊 Real-time crystallographic information")
    print()
    
    print("🎮 GUI CONTROLS:")
    print("   • Crystal Structure buttons: Switch between SC/BCC/FCC")
    print("   • Miller Indices spinboxes: Adjust h, k, l values")
    print("   • Common Planes buttons: Quick plane selection")
    print("   • Visualization checkboxes: Toggle display options")
    print("   • Reset View button: Return to default view")
    print("   • Save Image button: Export high-quality PNG")
    print()
    
    print("🖱️  3D INTERACTION:")
    print("   • Left-click + drag: Rotate crystal structure")
    print("   • Right-click + drag: Zoom in/out")
    print("   • Middle-click + drag: Pan the view")
    print("   • Scroll wheel: Zoom in/out")
    print()


def print_troubleshooting():
    """Print troubleshooting information."""
    print("🔧 TROUBLESHOOTING:")
    print("   1. GUI not opening:")
    print("      • Check DISPLAY variable: echo $DISPLAY")
    print("      • Install GUI packages: sudo pacman -S tk python-pyqt5")
    print("      • Try different backend: export MPLBACKEND=TkAgg")
    print()
    print("   2. Module import errors:")
    print("      • Activate virtual environment: source .venv/bin/activate")
    print("      • Install requirements: pip install -r requirements.txt")
    print()
    print("   3. Performance issues:")
    print("      • Close other applications")
    print("      • Reduce Miller plane resolution in miller_indices.py")
    print()


def main():
    """Main application entry point."""
    try:
        # Setup environment and check requirements
        if not setup_environment():
            return
        
        # Print features and usage information
        print_features()
        
        print("🚀 LAUNCHING APPLICATION...")
        print("=" * 60)
        
        # Create and run the crystal viewer application
        app = CrystalViewer()
        
        print("✅ GUI window should now be open!")
        print("   Look for: '🔬 Crystal Structure & Miller Indices Visualizer'")
        print()
        print("📖 The application will show:")
        print("   • Interactive 3D crystal structures")
        print("   • Miller indices planes visualization")
        print("   • Professional GUI controls")
        print("   • Real-time crystallographic data")
        print()
        print("🔄 Application running... Close the window to exit.")
        print("=" * 60)
        
        # Start the main application loop
        app.run()
        
        print("\n✅ Application closed successfully!")
        print("🎓 Thank you for exploring crystal structures!")
        
    except ImportError as e:
        print(f"\n❌ IMPORT ERROR: {e}")
        print("\n💡 SOLUTION:")
        print("   Make sure all required modules are in the same directory:")
        print("   • config.py")
        print("   • crystal_structures.py") 
        print("   • miller_indices.py")
        print("   • crystal_viewer.py")
        print("   • main.py (this file)")
        print()
        print("   Also ensure you have the required packages:")
        print("   pip install matplotlib numpy tkinter")
        
    except Exception as e:
        print(f"\n❌ UNEXPECTED ERROR: {e}")
        print("\n🔧 DEBUG INFORMATION:")
        print(f"   Python version: {sys.version}")
        print(f"   Matplotlib backend: {matplotlib.get_backend()}")
        print(f"   Working directory: {os.getcwd()}")
        print()
        print_troubleshooting()


if __name__ == "__main__":
    main()
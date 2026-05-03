"""
Cricket Video Processing GUI
Interactive graphical interface for video analysis
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path
import threading
import json
from typing import Optional
import time

try:
    from cricket_video_analysis import CricketVideoAnalysis
except ImportError:
    print("⚠️ Warning: cricket_video_analysis module not found")


class VideoProcessingGUI:
    """GUI for cricket video processing and analysis"""
    
    def __init__(self, root):
        """Initialize GUI"""
        self.root = root
        self.root.title("🏏 Cricket Video Processing System")
        self.root.geometry("1000x700")
        self.root.configure(bg="#f0f0f0")
        
        # Configure style
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure('TFrame', background='#f0f0f0')
        self.style.configure('TLabel', background='#f0f0f0', font=('Arial', 10))
        self.style.configure('TButton', font=('Arial', 10))
        self.style.configure('Header.TLabel', background='#f0f0f0', font=('Arial', 14, 'bold'))
        
        self.video_analyzer: Optional[CricketVideoAnalysis] = None
        self.selected_video_path: Optional[Path] = None
        self.analysis_thread: Optional[threading.Thread] = None
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup user interface"""
        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 15))
        
        title = ttk.Label(
            header_frame,
            text="🏏 Cricket Video Performance Analytics",
            style='Header.TLabel'
        )
        title.pack(side=tk.LEFT)
        
        # Video selection section
        video_frame = ttk.LabelFrame(main_frame, text="📹 Video Selection", padding=10)
        video_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.video_path_var = tk.StringVar(value="No video selected")
        video_path_label = ttk.Label(video_frame, textvariable=self.video_path_var, foreground="gray")
        video_path_label.pack(side=tk.LEFT, expand=True, padx=(0, 10))
        
        browse_btn = ttk.Button(
            video_frame,
            text="📂 Browse Video",
            command=self.browse_video
        )
        browse_btn.pack(side=tk.RIGHT)
        
        # Analysis options section
        options_frame = ttk.LabelFrame(main_frame, text="⚙️ Analysis Options", padding=10)
        options_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Checkboxes for analysis types
        self.detect_movement_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Detect Player Movements",
            variable=self.detect_movement_var
        ).pack(anchor=tk.W)
        
        self.analyze_batting_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Analyze Batting Techniques",
            variable=self.analyze_batting_var
        ).pack(anchor=tk.W)
        
        self.analyze_bowling_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Analyze Bowling Techniques",
            variable=self.analyze_bowling_var
        ).pack(anchor=tk.W)
        
        self.generate_highlights_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Generate Highlight Reels",
            variable=self.generate_highlights_var
        ).pack(anchor=tk.W)
        
        # Highlight duration slider
        highlight_frame = ttk.Frame(options_frame)
        highlight_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Label(highlight_frame, text="Max Highlight Reel Duration (seconds):").pack(side=tk.LEFT)
        self.duration_var = tk.IntVar(value=300)
        duration_spinbox = ttk.Spinbox(
            highlight_frame,
            from_=30,
            to=600,
            textvariable=self.duration_var,
            width=10
        )
        duration_spinbox.pack(side=tk.LEFT, padx=(10, 0))
        
        # Action buttons section
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.analyze_btn = ttk.Button(
            buttons_frame,
            text="🚀 Start Analysis",
            command=self.start_analysis
        )
        self.analyze_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.extract_highlights_btn = ttk.Button(
            buttons_frame,
            text="⭐ Extract Highlights Only",
            command=self.extract_highlights_only,
            state=tk.DISABLED
        )
        self.extract_highlights_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.open_results_btn = ttk.Button(
            buttons_frame,
            text="📊 View Results",
            command=self.view_results,
            state=tk.DISABLED
        )
        self.open_results_btn.pack(side=tk.LEFT)
        
        # Progress section
        progress_frame = ttk.LabelFrame(main_frame, text="📈 Analysis Progress", padding=10)
        progress_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100,
            mode='indeterminate'
        )
        self.progress_bar.pack(fill=tk.X, pady=(0, 10))
        
        # Log output
        ttk.Label(progress_frame, text="Analysis Log:").pack(anchor=tk.W)
        
        self.log_text = scrolledtext.ScrolledText(
            progress_frame,
            height=10,
            wrap=tk.WORD,
            font=('Courier', 9)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Status bar
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill=tk.X)
        
        self.status_var = tk.StringVar(value="Ready")
        status_label = ttk.Label(status_frame, textvariable=self.status_var, foreground="green")
        status_label.pack(side=tk.LEFT)
    
    def browse_video(self):
        """Browse for video file"""
        video_path = filedialog.askopenfilename(
            title="Select Cricket Match Video",
            filetypes=[
                ("Video Files", "*.mp4 *.avi *.mov *.mkv"),
                ("MP4 Files", "*.mp4"),
                ("All Files", "*.*")
            ]
        )
        
        if video_path:
            self.selected_video_path = Path(video_path)
            self.video_path_var.set(str(self.selected_video_path.name))
            self.status_var.set(f"Video selected: {self.selected_video_path.name}")
            self.extract_highlights_btn.config(state=tk.NORMAL)
    
    def log_message(self, message: str):
        """Log message to output"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update()
    
    def start_analysis(self):
        """Start video analysis in separate thread"""
        if not self.selected_video_path:
            messagebox.showerror("Error", "Please select a video file first")
            return
        
        # Disable button during analysis
        self.analyze_btn.config(state=tk.DISABLED)
        self.progress_bar.start()
        self.log_text.delete(1.0, tk.END)
        
        # Run analysis in separate thread
        self.analysis_thread = threading.Thread(
            target=self._run_analysis,
            daemon=True
        )
        self.analysis_thread.start()
    
    def _run_analysis(self):
        """Perform the analysis (runs in separate thread)"""
        try:
            self.log_message("🎬 Initializing video analysis...")
            self.video_analyzer = CricketVideoAnalysis(str(self.selected_video_path))
            
            self.log_message(f"📹 Video loaded: {self.selected_video_path.name}")
            self.log_message(f"   Duration: {self.video_analyzer.video_processor.total_frames / self.video_analyzer.video_processor.fps:.1f} seconds")
            self.log_message(f"   Resolution: {self.video_analyzer.video_processor.width}x{self.video_analyzer.video_processor.height}")
            self.log_message("")
            
            # Perform analysis based on selected options
            if self.detect_movement_var.get():
                self.log_message("📍 Detecting player movements...")
                self.video_analyzer.video_processor.detect_player_movements()
                self.log_message(f"   ✓ Detected movements from {len(self.video_analyzer.video_processor.player_positions)} frames")
                
                self.log_message("📊 Calculating movement patterns...")
                self.video_analyzer.video_processor.calculate_movement_patterns()
                self.log_message(f"   ✓ Calculated patterns for {len(self.video_analyzer.video_processor.movement_patterns)} players")
            
            if self.analyze_batting_var.get():
                self.log_message("🏏 Analyzing batting techniques...")
                self.video_analyzer.video_processor.analyze_batting_technique()
                batting_frames = len([t for t in self.video_analyzer.video_processor.technique_data if t.technique_type == 'batting'])
                self.log_message(f"   ✓ Analyzed {batting_frames} batting frames")
            
            if self.analyze_bowling_var.get():
                self.log_message("🎯 Analyzing bowling techniques...")
                self.video_analyzer.video_processor.analyze_bowling_technique()
                bowling_frames = len([t for t in self.video_analyzer.video_processor.technique_data if t.technique_type == 'bowling'])
                self.log_message(f"   ✓ Analyzed {bowling_frames} bowling frames")
            
            if self.generate_highlights_var.get():
                self.log_message("⭐ Detecting highlight moments...")
                self.video_analyzer.highlight_generator.detect_highlights()
                self.log_message(f"   ✓ Detected {len(self.video_analyzer.highlight_generator.highlights)} highlight moments")
                
                highlights_summary = self.video_analyzer.highlight_generator.generate_highlight_summary()
                self.log_message(f"   - Total highlight duration: {highlights_summary['total_highlight_duration']}s")
                self.log_message(f"   - Excitement index: {highlights_summary['excitement_index']}")
            
            self.log_message("")
            self.log_message("💾 Saving analysis results...")
            self.video_analyzer.video_processor.save_analysis(
                str(self.video_analyzer.analysis_output_dir)
            )
            
            if self.generate_highlights_var.get():
                self.video_analyzer.highlight_generator.save_highlights_metadata(
                    str(self.video_analyzer.analysis_output_dir / 'highlights_metadata.json')
                )
            
            self.log_message(f"   ✓ Results saved to {self.video_analyzer.analysis_output_dir}")
            
            self.log_message("")
            self.log_message("✅ ANALYSIS COMPLETE!")
            self.status_var.set("✅ Analysis complete - Results ready")
            self.open_results_btn.config(state=tk.NORMAL)
            
        except Exception as e:
            self.log_message(f"❌ Error: {str(e)}")
            self.status_var.set("❌ Analysis failed")
            messagebox.showerror("Analysis Error", f"An error occurred:\n{str(e)}")
        
        finally:
            self.progress_bar.stop()
            self.analyze_btn.config(state=tk.NORMAL)
    
    def extract_highlights_only(self):
        """Extract highlights without full analysis"""
        if not self.selected_video_path:
            messagebox.showerror("Error", "Please select a video file first")
            return
        
        self.progress_bar.start()
        self.log_text.delete(1.0, tk.END)
        self.extract_highlights_btn.config(state=tk.DISABLED)
        
        self.analysis_thread = threading.Thread(
            target=self._extract_highlights,
            daemon=True
        )
        self.analysis_thread.start()
    
    def _extract_highlights(self):
        """Extract highlights (runs in separate thread)"""
        try:
            self.log_message("🎬 Initializing highlight extraction...")
            self.video_analyzer = CricketVideoAnalysis(str(self.selected_video_path))
            
            self.log_message("⭐ Detecting highlight moments...")
            self.video_analyzer.highlight_generator.detect_highlights()
            self.log_message(f"   ✓ Detected {len(self.video_analyzer.highlight_generator.highlights)} highlights")
            
            self.log_message("\n🎥 Extracting highlight clips...")
            output_dir = self.video_analyzer.analysis_output_dir / 'highlight_clips'
            clips = self.video_analyzer.extract_highlights_only(str(output_dir))
            self.log_message(f"   ✓ Extracted {len(clips)} clips to {output_dir}")
            
            self.log_message("\n💾 Saving highlight metadata...")
            self.video_analyzer.highlight_generator.save_highlights_metadata(
                str(self.video_analyzer.analysis_output_dir / 'highlights_metadata.json')
            )
            
            self.log_message("\n✅ HIGHLIGHT EXTRACTION COMPLETE!")
            self.status_var.set("✅ Highlights extracted - Ready to view")
            self.open_results_btn.config(state=tk.NORMAL)
            
        except Exception as e:
            self.log_message(f"❌ Error: {str(e)}")
            self.status_var.set("❌ Extraction failed")
            messagebox.showerror("Extraction Error", f"An error occurred:\n{str(e)}")
        
        finally:
            self.progress_bar.stop()
            self.extract_highlights_btn.config(state=tk.NORMAL)
    
    def view_results(self):
        """Open results directory"""
        if self.video_analyzer:
            results_dir = self.video_analyzer.analysis_output_dir
            
            try:
                import subprocess
                import sys
                
                if sys.platform == 'win32':
                    subprocess.Popen(['explorer', str(results_dir)])
                elif sys.platform == 'darwin':
                    subprocess.Popen(['open', str(results_dir)])
                else:
                    subprocess.Popen(['xdg-open', str(results_dir)])
                
                self.status_var.set(f"Opening results directory: {results_dir}")
            
            except Exception as e:
                messagebox.showerror("Error", f"Could not open directory:\n{str(e)}")


def main():
    """Main entry point"""
    root = tk.Tk()
    app = VideoProcessingGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

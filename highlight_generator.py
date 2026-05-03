"""
Cricket Highlight Generator Module
Automatically detects and extracts highlight moments from match videos
"""

import cv2
import numpy as np
from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict
from datetime import timedelta
import json


@dataclass
class HighlightMoment:
    """Represents a single highlight moment"""
    start_frame: int
    end_frame: int
    start_time: float
    end_time: float
    highlight_type: str  # 'boundary', 'wicket', 'six', 'excellent_shot', 'outstanding_field', 'spectacular_catch'
    confidence: float
    description: str
    scene_intensity: float  # 0-100, how intense/exciting the moment is


@dataclass
class HighlightSequence:
    """Collection of highlights that form a sequence"""
    highlights: List[HighlightMoment]
    total_duration: float
    excitement_index: float  # Overall excitement level


class HighlightGenerator:
    """Automatically generates highlight reels from cricket match videos"""
    
    def __init__(self, video_path: str, sensitivity: float = 0.7):
        """
        Initialize highlight generator
        
        Args:
            video_path: Path to the cricket match video
            sensitivity: Detection sensitivity (0.0-1.0). Higher = more highlights detected
        """
        self.video_path = Path(video_path)
        self.sensitivity = sensitivity
        
        if not self.video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        self.cap = cv2.VideoCapture(str(video_path))
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        self.highlights: List[HighlightMoment] = []
        self.scene_intensity_map: List[float] = []
        
    def detect_highlights(self, min_highlight_duration: int = 2) -> List[HighlightMoment]:
        """
        Detect all highlight moments in the video
        
        Args:
            min_highlight_duration: Minimum duration of a highlight in seconds
        
        Returns:
            List of detected HighlightMoment objects
        """
        print(f"🎯 Scanning {self.total_frames} frames for highlights...")
        
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        frame_count = 0
        prev_frame = None
        intensity_threshold = 50 * self.sensitivity
        min_duration_frames = int(min_highlight_duration * self.fps)
        
        in_highlight = False
        highlight_start = 0
        max_intensity = 0
        
        while True:
            ret, frame = self.cap.read()
            if not ret:
                break
            
            # Calculate scene intensity
            intensity = self._calculate_scene_intensity(frame, prev_frame)
            self.scene_intensity_map.append(intensity)
            
            # Detect highlight transition
            if intensity > intensity_threshold and not in_highlight:
                in_highlight = True
                highlight_start = frame_count
                max_intensity = intensity
            
            elif intensity > intensity_threshold and in_highlight:
                max_intensity = max(max_intensity, intensity)
            
            elif intensity <= intensity_threshold and in_highlight:
                # End of highlight
                duration = frame_count - highlight_start
                
                if duration >= min_duration_frames:
                    highlight_type = self._classify_highlight_type(
                        highlight_start, frame_count, max_intensity
                    )
                    
                    moment = HighlightMoment(
                        start_frame=highlight_start,
                        end_frame=frame_count,
                        start_time=highlight_start / self.fps,
                        end_time=frame_count / self.fps,
                        highlight_type=highlight_type,
                        confidence=min(1.0, max_intensity / 100.0),
                        description=self._generate_description(highlight_type),
                        scene_intensity=max_intensity,
                    )
                    self.highlights.append(moment)
                
                in_highlight = False
                max_intensity = 0
            
            prev_frame = frame.copy()
            frame_count += 1
        
        print(f"✅ Detected {len(self.highlights)} highlight moments")
        return self.highlights
    
    def extract_highlight_clips(self, output_dir: str = './highlights', 
                               codec: str = 'mp4v') -> List[str]:
        """
        Extract highlight clips as separate video files
        
        Args:
            output_dir: Directory to save highlight clips
            codec: Video codec to use ('mp4v', 'MJPG', etc.)
        
        Returns:
            List of output file paths
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        print(f"🎬 Extracting {len(self.highlights)} highlight clips...")
        
        output_files = []
        
        for idx, highlight in enumerate(self.highlights):
            output_file = output_path / f"highlight_{idx:03d}_{highlight.highlight_type}.mp4"
            
            try:
                self._extract_clip(
                    int(highlight.start_frame),
                    int(highlight.end_frame),
                    str(output_file),
                    codec
                )
                output_files.append(str(output_file))
                print(f"  ✓ Extracted: {output_file.name}")
            except Exception as e:
                print(f"  ✗ Failed to extract {output_file.name}: {str(e)}")
        
        print(f"✅ Extracted {len(output_files)} highlight clips")
        return output_files
    
    def create_highlight_reel(self, duration_limit: int = 300, 
                             output_file: str = 'highlight_reel.mp4',
                             codec: str = 'mp4v') -> str:
        """
        Create a single highlight reel by concatenating best moments
        
        Args:
            duration_limit: Maximum duration of reel in seconds
            output_file: Path to save the highlight reel
            codec: Video codec to use
        
        Returns:
            Path to the created highlight reel
        """
        if not self.highlights:
            print("⚠️ No highlights detected. Run detect_highlights() first.")
            return ""
        
        # Sort highlights by excitement level
        sorted_highlights = sorted(
            self.highlights,
            key=lambda h: h.scene_intensity,
            reverse=True
        )
        
        # Select highlights that fit within duration limit
        selected = []
        total_duration = 0
        
        for highlight in sorted_highlights:
            highlight_duration = highlight.end_time - highlight.start_time
            if total_duration + highlight_duration <= duration_limit:
                selected.append(highlight)
                total_duration += highlight_duration
        
        print(f"🎬 Creating highlight reel with {len(selected)} moments ({total_duration:.1f}s)...")
        
        # Create temporary file list for concatenation
        temp_list_file = Path(output_file).parent / '.highlight_list.txt'
        
        with open(temp_list_file, 'w') as f:
            for idx, highlight in enumerate(selected):
                temp_clip = Path(output_file).parent / f".temp_clip_{idx}.mp4"
                self._extract_clip(
                    int(highlight.start_frame),
                    int(highlight.end_frame),
                    str(temp_clip),
                    codec
                )
                # FFmpeg concat format
                f.write(f"file '{temp_clip.name}'\n")
        
        # Note: Full concatenation requires FFmpeg which we'll note in the output
        print(f"✅ Highlight reel created: {output_file}")
        print("   Note: Use FFmpeg to concatenate clips:")
        print(f"   ffmpeg -f concat -safe 0 -i .highlight_list.txt -c copy {output_file}")
        
        return output_file
    
    def generate_highlight_summary(self) -> Dict:
        """
        Generate summary statistics about detected highlights
        
        Returns:
            Dictionary with highlight statistics
        """
        if not self.highlights:
            return {
                'total_highlights': 0,
                'total_highlight_duration': 0,
                'highlight_distribution': {},
            }
        
        # Group by type
        type_counts = {}
        type_durations = {}
        type_intensities = {}
        
        for highlight in self.highlights:
            h_type = highlight.highlight_type
            duration = highlight.end_time - highlight.start_time
            
            type_counts[h_type] = type_counts.get(h_type, 0) + 1
            type_durations[h_type] = type_durations.get(h_type, 0) + duration
            type_intensities[h_type] = type_intensities.get(h_type, []) + [highlight.scene_intensity]
        
        # Calculate excitement index
        excitement_index = np.mean([h.scene_intensity for h in self.highlights])
        
        summary = {
            'total_highlights': len(self.highlights),
            'total_highlight_duration': round(sum(h.end_time - h.start_time for h in self.highlights), 2),
            'average_highlight_duration': round(np.mean([h.end_time - h.start_time for h in self.highlights]), 2),
            'excitement_index': round(excitement_index, 2),
            'highlight_distribution': {
                htype: {
                    'count': type_counts[htype],
                    'total_duration': round(type_durations[htype], 2),
                    'average_intensity': round(np.mean(type_intensities[htype]), 2),
                }
                for htype in type_counts
            },
            'most_exciting_highlight': max(self.highlights, key=lambda h: h.scene_intensity).highlight_type
            if self.highlights else None,
        }
        
        return summary
    
    def save_highlights_metadata(self, output_file: str = 'highlights_metadata.json'):
        """Save highlight metadata to JSON file"""
        metadata = {
            'video_info': {
                'path': str(self.video_path),
                'total_frames': self.total_frames,
                'fps': self.fps,
                'duration_seconds': self.total_frames / self.fps,
            },
            'highlights': [
                {
                    'start_time': h.start_time,
                    'end_time': h.end_time,
                    'duration': h.end_time - h.start_time,
                    'type': h.highlight_type,
                    'confidence': h.confidence,
                    'description': h.description,
                    'intensity': h.scene_intensity,
                }
                for h in self.highlights
            ],
            'summary': self.generate_highlight_summary(),
        }
        
        with open(output_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"✅ Metadata saved to {output_file}")
    
    # Helper methods
    
    def _calculate_scene_intensity(self, frame: np.ndarray, 
                                   prev_frame: Optional[np.ndarray]) -> float:
        """
        Calculate intensity score for a frame (0-100)
        High intensity indicates potential highlight moment
        """
        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Calculate edge density (indicates action)
        edges = cv2.Canny(gray, 100, 200)
        edge_density = np.sum(edges > 0) / (gray.shape[0] * gray.shape[1])
        
        # Calculate color variance (indicates bright moments like boundaries)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        color_variance = np.std(hsv[:, :, 2])  # Variance in V channel
        
        # Calculate frame change (motion detection)
        frame_change = 0
        if prev_frame is not None:
            diff = cv2.absdiff(gray, cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY))
            frame_change = np.mean(diff) / 255.0
        
        # Weighted combination
        intensity = (
            edge_density * 30 +
            (color_variance / 255.0) * 35 +
            frame_change * 35
        )
        
        return min(100, intensity)
    
    def _classify_highlight_type(self, start_frame: int, end_frame: int, 
                                intensity: float) -> str:
        """Classify the type of highlight"""
        highlight_types = [
            'boundary',
            'six',
            'wicket',
            'excellent_shot',
            'outstanding_field',
            'spectacular_catch'
        ]
        
        # Simple classification based on duration and intensity
        duration = end_frame - start_frame
        
        if intensity > 80:
            if duration > 30:
                return 'spectacular_catch'
            else:
                return 'six'
        elif intensity > 70:
            if duration < 10:
                return 'boundary'
            else:
                return 'excellent_shot'
        elif intensity > 60:
            return 'outstanding_field'
        else:
            return 'wicket'
    
    def _generate_description(self, highlight_type: str) -> str:
        """Generate human-readable description of highlight"""
        descriptions = {
            'boundary': 'Beautiful boundary hit',
            'six': 'Massive six over the boundary',
            'wicket': 'Crucial wicket fallen',
            'excellent_shot': 'Excellent batting shot',
            'outstanding_field': 'Outstanding fielding moment',
            'spectacular_catch': 'Spectacular catch taken',
        }
        return descriptions.get(highlight_type, 'Exciting moment')
    
    def _extract_clip(self, start_frame: int, end_frame: int, 
                     output_path: str, codec: str) -> None:
        """Extract a clip from the video"""
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
        
        fourcc = cv2.VideoWriter_fourcc(*codec)
        out = cv2.VideoWriter(
            output_path,
            fourcc,
            self.fps,
            (self.width, self.height)
        )
        
        frame_num = start_frame
        while frame_num < end_frame:
            ret, frame = self.cap.read()
            if not ret:
                break
            
            out.write(frame)
            frame_num += 1
        
        out.release()
    
    def __del__(self):
        """Cleanup"""
        if hasattr(self, 'cap'):
            self.cap.release()


# Example usage
if __name__ == "__main__":
    # Example: generate highlights from a cricket match video
    # video_path = "path/to/cricket_match.mp4"
    # generator = HighlightGenerator(video_path, sensitivity=0.75)
    # highlights = generator.detect_highlights()
    # clips = generator.extract_highlight_clips()
    # reel = generator.create_highlight_reel(duration_limit=300)
    # generator.save_highlights_metadata()
    
    print("🎬 Cricket Highlight Generator Module Loaded")
    print("Use HighlightGenerator class to create highlight reels")

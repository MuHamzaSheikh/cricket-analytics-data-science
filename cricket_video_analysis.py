"""
Cricket Video Analysis Integration Module
Main entry point for video processing and performance analysis
"""

import json
from pathlib import Path
from typing import Dict, Optional, List
from video_processor import VideoProcessor
from highlight_generator import HighlightGenerator
from performance_analyzer import PerformanceAnalyzer, PlayerPerformanceMetrics


class CricketVideoAnalysis:
    """
    Comprehensive cricket video analysis system
    Integrates player movement detection, technique analysis, and highlight generation
    """
    
    def __init__(self, video_path: str):
        """
        Initialize video analysis system
        
        Args:
            video_path: Path to the cricket match video
        """
        self.video_path = Path(video_path)
        
        if not self.video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        self.video_processor = VideoProcessor(str(video_path))
        self.highlight_generator = HighlightGenerator(str(video_path))
        self.performance_analyzer = PerformanceAnalyzer()
        
        self.analysis_output_dir = Path('.video_analysis_output')
        self.analysis_output_dir.mkdir(exist_ok=True)
        
        print(f"✅ Initialized Cricket Video Analysis for: {video_path}")
    
    def analyze_full_video(self, generate_highlights: bool = True) -> Dict:
        """
        Perform complete video analysis pipeline
        
        Args:
            generate_highlights: Whether to generate highlight reels
        
        Returns:
            Dictionary with complete analysis results
        """
        print("\n" + "="*60)
        print("🏏 CRICKET VIDEO ANALYSIS - FULL PIPELINE")
        print("="*60 + "\n")
        
        # Step 1: Player movement analysis
        print("\n📍 STEP 1: Analyzing Player Movements...")
        self.video_processor.detect_player_movements()
        self.video_processor.calculate_movement_patterns()
        
        # Step 2: Technique analysis
        print("\n🎯 STEP 2: Analyzing Batting Techniques...")
        self.video_processor.analyze_batting_technique()
        
        print("\n🎯 STEP 3: Analyzing Bowling Techniques...")
        self.video_processor.analyze_bowling_technique()
        
        # Step 3: Generate highlights if requested
        if generate_highlights:
            print("\n⭐ STEP 4: Detecting Highlight Moments...")
            self.highlight_generator.detect_highlights()
            highlights_summary = self.highlight_generator.generate_highlight_summary()
            print(f"\n   Summary:")
            print(f"   - Total highlights detected: {highlights_summary['total_highlights']}")
            print(f"   - Total highlight duration: {highlights_summary['total_highlight_duration']}s")
            print(f"   - Excitement index: {highlights_summary['excitement_index']}")
        
        # Step 4: Performance analysis
        print("\n📊 STEP 5: Generating Performance Analysis...")
        performance_report = self.video_processor.generate_performance_report()
        
        # Save all results
        print("\n💾 STEP 6: Saving Analysis Results...")
        self.video_processor.save_analysis(str(self.analysis_output_dir))
        
        if generate_highlights:
            self.highlight_generator.save_highlights_metadata(
                str(self.analysis_output_dir / 'highlights_metadata.json')
            )
        
        # Compile final results
        final_results = {
            'video_info': self.video_processor.get_video_info(),
            'movement_analysis': performance_report['movement_summary'],
            'batting_analysis': performance_report['batting_summary'],
            'bowling_analysis': performance_report['bowling_summary'],
            'highlights': highlights_summary if generate_highlights else None,
            'analysis_output_directory': str(self.analysis_output_dir),
        }
        
        print("\n" + "="*60)
        print("✅ VIDEO ANALYSIS COMPLETE")
        print("="*60)
        
        return final_results
    
    def extract_highlights_only(self, output_dir: str = './highlights') -> List[str]:
        """
        Extract only highlight clips without full analysis
        
        Args:
            output_dir: Directory to save highlight clips
        
        Returns:
            List of extracted highlight file paths
        """
        print("\n🎬 Extracting Highlight Clips...")
        
        if not self.highlight_generator.highlights:
            print("⚠️ Detecting highlights first...")
            self.highlight_generator.detect_highlights()
        
        output_files = self.highlight_generator.extract_highlight_clips(output_dir)
        print(f"✅ Extracted {len(output_files)} highlight clips")
        
        return output_files
    
    def create_highlight_reel(self, duration_limit: int = 300, 
                            output_file: str = 'match_highlights.mp4') -> str:
        """
        Create a single highlight reel
        
        Args:
            duration_limit: Maximum duration of reel in seconds
            output_file: Output file path
        
        Returns:
            Path to the created reel
        """
        print("\n🎥 Creating Highlight Reel...")
        
        if not self.highlight_generator.highlights:
            print("⚠️ Detecting highlights first...")
            self.highlight_generator.detect_highlights()
        
        reel_path = self.highlight_generator.create_highlight_reel(
            duration_limit=duration_limit,
            output_file=output_file
        )
        
        return reel_path
    
    def analyze_specific_moments(self, start_time: float, end_time: float) -> Dict:
        """
        Analyze specific time range in video
        
        Args:
            start_time: Start time in seconds
            end_time: End time in seconds
        
        Returns:
            Dictionary with analysis for that moment
        """
        print(f"\n🔍 Analyzing specific moment: {start_time:.1f}s - {end_time:.1f}s")
        
        fps = self.video_processor.fps
        start_frame = int(start_time * fps)
        end_frame = int(end_time * fps)
        
        # Extract movements in this range
        moment_movements = [
            p for p in self.video_processor.player_positions
            if start_frame <= p.frame_number <= end_frame
        ]
        
        # Extract techniques in this range
        moment_techniques = [
            t for t in self.video_processor.technique_data
            if start_frame <= t.frame_number <= end_frame
        ]
        
        analysis = {
            'time_range': f"{start_time:.1f}s - {end_time:.1f}s",
            'movements_detected': len(moment_movements),
            'techniques_detected': len(moment_techniques),
            'batting_moments': len([t for t in moment_techniques if t.technique_type == 'batting']),
            'bowling_moments': len([t for t in moment_techniques if t.technique_type == 'bowling']),
        }
        
        if moment_techniques:
            analysis['average_technique_score'] = sum(t.technique_score for t in moment_techniques) / len(moment_techniques)
        
        return analysis
    
    def generate_player_card(self, player_index: int = 0) -> Dict:
        """
        Generate a player performance card
        
        Args:
            player_index: Index of the player in detected patterns
        
        Returns:
            Dictionary with player performance details
        """
        print(f"\n🎯 Generating Player Performance Card...")
        
        if not self.video_processor.movement_patterns:
            print("⚠️ No movement patterns found. Run full analysis first.")
            return {}
        
        if player_index >= len(self.video_processor.movement_patterns):
            print(f"⚠️ Player index {player_index} not found")
            return {}
        
        pattern = list(self.video_processor.movement_patterns.values())[player_index]
        
        # Filter techniques for this general area (approximate)
        related_techniques = self.video_processor.technique_data
        
        player_card = {
            'player_id': pattern.player_id,
            'movement_profile': {
                'total_distance': pattern.total_distance,
                'average_speed': pattern.avg_speed,
                'max_speed': pattern.max_speed,
                'activity_level': pattern.activity_level,
                'acceleration_zones': pattern.acceleration_zones,
            },
            'technique_profile': {
                'batting_moments': len([t for t in related_techniques if t.technique_type == 'batting']),
                'bowling_moments': len([t for t in related_techniques if t.technique_type == 'bowling']),
                'average_technique_score': sum(t.technique_score for t in related_techniques) / len(related_techniques) if related_techniques else 0,
            },
            'estimated_role': self._estimate_player_role(pattern, related_techniques),
        }
        
        return player_card
    
    def compare_match_segments(self, segments: List[tuple]) -> Dict:
        """
        Compare performance across different match segments
        
        Args:
            segments: List of (start_time, end_time) tuples in seconds
        
        Returns:
            Dictionary comparing performance across segments
        """
        print(f"\n📊 Comparing Performance Across {len(segments)} Segments...")
        
        comparison = {
            'segments': []
        }
        
        fps = self.video_processor.fps
        
        for start, end in segments:
            start_frame = int(start * fps)
            end_frame = int(end * fps)
            
            segment_data = {
                'time_range': f"{start:.1f}s - {end:.1f}s",
                'duration': end - start,
                'movements': len([p for p in self.video_processor.player_positions 
                                 if start_frame <= p.frame_number <= end_frame]),
                'techniques': len([t for t in self.video_processor.technique_data 
                                  if start_frame <= t.frame_number <= end_frame]),
            }
            comparison['segments'].append(segment_data)
        
        # Calculate statistics
        if comparison['segments']:
            avg_movements = sum(s['movements'] for s in comparison['segments']) / len(comparison['segments'])
            avg_techniques = sum(s['techniques'] for s in comparison['segments']) / len(comparison['segments'])
            
            comparison['statistics'] = {
                'average_movements_per_segment': round(avg_movements, 2),
                'average_techniques_per_segment': round(avg_techniques, 2),
            }
        
        return comparison
    
    def save_comprehensive_report(self, output_file: str = 'cricket_video_analysis_report.json') -> str:
        """
        Save comprehensive analysis report
        
        Returns:
            Path to the saved report
        """
        print(f"\n📄 Saving Comprehensive Report to {output_file}...")
        
        report = {
            'video_file': str(self.video_path),
            'video_info': self.video_processor.get_video_info(),
            'movement_analysis': self.video_processor.generate_performance_report()['movement_summary'],
            'technique_analysis': {
                'batting_frames': len([t for t in self.video_processor.technique_data if t.technique_type == 'batting']),
                'bowling_frames': len([t for t in self.video_processor.technique_data if t.technique_type == 'bowling']),
            },
            'total_movement_patterns': len(self.video_processor.movement_patterns),
            'output_directory': str(self.analysis_output_dir),
        }
        
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"✅ Report saved to {output_file}")
        return output_file
    
    # Helper methods
    
    def _estimate_player_role(self, pattern, techniques) -> str:
        """Estimate player role based on activity"""
        batting_count = len([t for t in techniques if t.technique_type == 'batting'])
        bowling_count = len([t for t in techniques if t.technique_type == 'bowling'])
        
        if batting_count > bowling_count:
            return 'Batsman'
        elif bowling_count > batting_count:
            return 'Bowler'
        else:
            return 'All-rounder'


def main():
    """
    Example usage of CricketVideoAnalysis
    """
    import sys
    
    if len(sys.argv) < 2:
        print("\n🏏 Cricket Video Analysis System")
        print("="*60)
        print("\nUsage: python cricket_video_analysis.py <video_path> [options]")
        print("\nOptions:")
        print("  --full          Full analysis with highlights (default)")
        print("  --movement      Movement analysis only")
        print("  --techniques    Technique analysis only")
        print("  --highlights    Highlight extraction only")
        print("  --output DIR    Specify output directory")
        print("\nExample:")
        print("  python cricket_video_analysis.py match.mp4 --full")
        print("  python cricket_video_analysis.py match.mp4 --highlights --output ./highlights")
        return
    
    video_path = sys.argv[1]
    
    try:
        analysis = CricketVideoAnalysis(video_path)
        
        # Check for options
        if '--highlights' in sys.argv:
            output_dir = './highlights'
            if '--output' in sys.argv:
                idx = sys.argv.index('--output')
                output_dir = sys.argv[idx + 1]
            
            analysis.extract_highlights_only(output_dir)
        else:
            # Default: full analysis
            results = analysis.analyze_full_video(generate_highlights=True)
            analysis.save_comprehensive_report()
            
            print("\n📊 ANALYSIS RESULTS SUMMARY:")
            print(json.dumps(results, indent=2, default=str))
    
    except Exception as e:
        print(f"\n❌ Error during analysis: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

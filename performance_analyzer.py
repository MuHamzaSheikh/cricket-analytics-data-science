"""
Performance Analyzer Module
Integrates video analysis with cricket match statistics
"""

import json
import numpy as np
import pandas as pd
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple
from datetime import datetime


@dataclass
class PlayerPerformanceMetrics:
    """Comprehensive performance metrics for a player"""
    player_name: Optional[str]
    role: str  # 'batsman', 'bowler', 'fielder'
    
    # Movement metrics
    total_distance_covered: float
    average_speed: float
    max_speed: float
    activity_level: str
    
    # Batting metrics
    shots_played: int
    primary_shot_type: Optional[str]
    batting_technique_score: float
    consistency_score: float
    
    # Bowling metrics
    deliveries_analyzed: int
    primary_delivery_type: Optional[str]
    bowling_technique_score: float
    accuracy_score: float
    
    # Overall performance
    overall_performance_score: float
    stamina_level: str  # 'low', 'medium', 'high'
    match_impact_rating: float  # 0-100


@dataclass
class TeamPerformanceAnalysis:
    """Analysis of team performance from video"""
    team_name: str
    players: List[PlayerPerformanceMetrics]
    
    team_cohesion_score: float  # How well players move together
    overall_intensity: float
    key_performers: List[str]
    areas_for_improvement: List[str]
    match_readiness_score: float  # 0-100


class PerformanceAnalyzer:
    """Analyzes performance metrics from video and cricket data"""
    
    def __init__(self):
        """Initialize performance analyzer"""
        self.player_metrics: Dict[str, PlayerPerformanceMetrics] = {}
        self.team_analysis: Optional[TeamPerformanceAnalysis] = None
        self.movement_data = {}
        self.technique_data = {}
        
    def load_video_analysis(self, video_analysis_dir: str) -> None:
        """
        Load video analysis data from files
        
        Args:
            video_analysis_dir: Directory containing video analysis JSON files
        """
        analysis_path = Path(video_analysis_dir)
        
        print(f"📂 Loading video analysis from {analysis_path}...")
        
        # Load movement data
        movement_file = analysis_path / 'movement_data.json'
        if movement_file.exists():
            with open(movement_file, 'r') as f:
                self.movement_data = json.load(f)
            print(f"  ✓ Loaded {len(self.movement_data)} movement points")
        
        # Load technique data
        technique_file = analysis_path / 'technique_analysis.json'
        if technique_file.exists():
            with open(technique_file, 'r') as f:
                self.technique_data = json.load(f)
            print(f"  ✓ Loaded {len(self.technique_data)} technique frames")
        
        # Load performance report
        report_file = analysis_path / 'performance_report.json'
        if report_file.exists():
            with open(report_file, 'r') as f:
                self.performance_report = json.load(f)
            print(f"  ✓ Loaded performance report")
    
    def create_player_metrics(self, player_name: str, role: str,
                             movement_pattern: Dict,
                             technique_data: List[Dict]) -> PlayerPerformanceMetrics:
        """
        Create comprehensive metrics for a player
        
        Args:
            player_name: Name of the player
            role: Player role ('batsman', 'bowler', 'fielder')
            movement_pattern: Movement data from video
            technique_data: Technique analysis data
        
        Returns:
            PlayerPerformanceMetrics object
        """
        
        # Extract batting metrics
        batting_techniques = [t for t in technique_data if t.get('type') == 'batting']
        batting_score = np.mean([t['score'] for t in batting_techniques]) if batting_techniques else 0
        primary_shot = (
            max(batting_techniques, key=lambda x: x['score'])['shot_type']
            if batting_techniques else None
        )
        
        # Extract bowling metrics
        bowling_techniques = [t for t in technique_data if t.get('type') == 'bowling']
        bowling_score = np.mean([t['score'] for t in bowling_techniques]) if bowling_techniques else 0
        
        # Movement metrics
        total_distance = movement_pattern.get('total_distance', 0)
        avg_speed = movement_pattern.get('avg_speed', 0)
        max_speed = movement_pattern.get('max_speed', 0)
        activity_level = movement_pattern.get('activity_level', 'low')
        
        # Calculate overall performance score
        weights = {
            'batting': 0.3 if role == 'batsman' else 0.1,
            'bowling': 0.3 if role == 'bowler' else 0.1,
            'movement': 0.2,
            'consistency': 0.1,
        }
        
        overall_score = (
            batting_score * weights['batting'] +
            bowling_score * weights['bowling'] +
            (avg_speed / max(max_speed, 1)) * 100 * weights['movement'] +
            self._calculate_consistency(technique_data) * weights['consistency']
        )
        
        # Determine stamina level
        if avg_speed > 20:
            stamina_level = 'high'
        elif avg_speed > 10:
            stamina_level = 'medium'
        else:
            stamina_level = 'low'
        
        metrics = PlayerPerformanceMetrics(
            player_name=player_name,
            role=role,
            total_distance_covered=round(total_distance, 2),
            average_speed=round(avg_speed, 2),
            max_speed=round(max_speed, 2),
            activity_level=activity_level,
            shots_played=len(batting_techniques),
            primary_shot_type=primary_shot,
            batting_technique_score=round(batting_score, 2),
            consistency_score=round(self._calculate_consistency(technique_data), 2),
            deliveries_analyzed=len(bowling_techniques),
            primary_delivery_type=self._get_primary_bowling_type(bowling_techniques),
            bowling_technique_score=round(bowling_score, 2),
            accuracy_score=round(self._calculate_accuracy(bowling_techniques), 2),
            overall_performance_score=round(overall_score, 2),
            stamina_level=stamina_level,
            match_impact_rating=round(min(100, overall_score * 1.1), 2),
        )
        
        return metrics
    
    def create_team_analysis(self, team_name: str, 
                           players_metrics: List[PlayerPerformanceMetrics]) -> TeamPerformanceAnalysis:
        """
        Create team-level performance analysis
        
        Args:
            team_name: Name of the team
            players_metrics: List of player metrics
        
        Returns:
            TeamPerformanceAnalysis object
        """
        
        # Calculate team statistics
        avg_performance = np.mean([p.overall_performance_score for p in players_metrics])
        
        # Find key performers
        sorted_players = sorted(
            players_metrics,
            key=lambda p: p.overall_performance_score,
            reverse=True
        )
        key_performers = [p.player_name for p in sorted_players[:3]]
        
        # Identify areas for improvement
        areas_for_improvement = []
        
        batsmen = [p for p in players_metrics if p.role == 'batsman']
        if batsmen and np.mean([p.batting_technique_score for p in batsmen]) < 70:
            areas_for_improvement.append("Batting technique consistency")
        
        bowlers = [p for p in players_metrics if p.role == 'bowler']
        if bowlers and np.mean([p.bowling_technique_score for p in bowlers]) < 70:
            areas_for_improvement.append("Bowling accuracy and line")
        
        if np.mean([p.average_speed for p in players_metrics]) < 15:
            areas_for_improvement.append("Player movement and agility")
        
        # Calculate team cohesion (based on synchronized movement)
        distances = [p.total_distance_covered for p in players_metrics]
        cohesion_score = 100 - (np.std(distances) / np.mean(distances) * 50) if np.mean(distances) > 0 else 50
        
        analysis = TeamPerformanceAnalysis(
            team_name=team_name,
            players=players_metrics,
            team_cohesion_score=round(max(0, min(100, cohesion_score)), 2),
            overall_intensity=round(avg_performance, 2),
            key_performers=key_performers,
            areas_for_improvement=areas_for_improvement if areas_for_improvement else ["Continue good form"],
            match_readiness_score=round(avg_performance * 0.95, 2),
        )
        
        self.team_analysis = analysis
        return analysis
    
    def generate_performance_report(self, include_recommendations: bool = True) -> Dict:
        """
        Generate comprehensive performance report
        
        Returns:
            Dictionary with detailed performance analysis
        """
        
        if not self.player_metrics and not self.team_analysis:
            return {"error": "No performance data available"}
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'summary': self._generate_summary(),
            'player_analysis': self._generate_player_analysis(),
            'team_analysis': self._generate_team_analysis(),
        }
        
        if include_recommendations:
            report['recommendations'] = self._generate_recommendations()
        
        return report
    
    def export_to_csv(self, output_dir: str = '.') -> List[str]:
        """
        Export performance metrics to CSV files
        
        Returns:
            List of exported file paths
        """
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        exported_files = []
        
        # Export player metrics
        if self.player_metrics:
            player_data = [asdict(m) for m in self.player_metrics.values()]
            df = pd.DataFrame(player_data)
            player_file = output_path / 'player_performance_metrics.csv'
            df.to_csv(player_file, index=False)
            exported_files.append(str(player_file))
            print(f"✅ Exported player metrics to {player_file.name}")
        
        # Export team analysis
        if self.team_analysis:
            team_data = {
                'team_name': self.team_analysis.team_name,
                'team_cohesion_score': self.team_analysis.team_cohesion_score,
                'overall_intensity': self.team_analysis.overall_intensity,
                'match_readiness_score': self.team_analysis.match_readiness_score,
                'key_performers': ', '.join(self.team_analysis.key_performers),
                'areas_for_improvement': '; '.join(self.team_analysis.areas_for_improvement),
            }
            df = pd.DataFrame([team_data])
            team_file = output_path / 'team_performance_analysis.csv'
            df.to_csv(team_file, index=False)
            exported_files.append(str(team_file))
            print(f"✅ Exported team analysis to {team_file.name}")
        
        return exported_files
    
    def save_report_json(self, output_file: str = 'performance_report.json') -> None:
        """Save performance report to JSON file"""
        report = self.generate_performance_report()
        
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"✅ Report saved to {output_file}")
    
    # Helper methods
    
    def _calculate_consistency(self, technique_data: List[Dict]) -> float:
        """Calculate consistency score based on technique variance"""
        if not technique_data:
            return 0
        
        scores = [t.get('score', 0) for t in technique_data]
        if len(scores) < 2:
            return 100
        
        # Lower standard deviation = higher consistency
        std_dev = np.std(scores)
        consistency = 100 - (std_dev * 2)  # Scale appropriately
        return max(0, min(100, consistency))
    
    def _calculate_accuracy(self, bowling_techniques: List[Dict]) -> float:
        """Calculate bowling accuracy score"""
        if not bowling_techniques:
            return 0
        
        # Based on technique scores and delivery types
        scores = [t.get('score', 0) for t in bowling_techniques]
        
        # Penalize less consistent bowling
        std_dev = np.std(scores)
        accuracy = np.mean(scores) - (std_dev * 1.5)
        
        return max(0, min(100, accuracy))
    
    def _get_primary_bowling_type(self, bowling_techniques: List[Dict]) -> Optional[str]:
        """Get most common bowling type"""
        if not bowling_techniques:
            return None
        
        types = [t.get('shot_type') for t in bowling_techniques]
        from collections import Counter
        type_counts = Counter(types)
        
        return type_counts.most_common(1)[0][0] if type_counts else None
    
    def _generate_summary(self) -> Dict:
        """Generate performance summary"""
        summary = {
            'analysis_timestamp': datetime.now().isoformat(),
            'total_players_analyzed': len(self.player_metrics),
        }
        
        if self.team_analysis:
            summary['team_name'] = self.team_analysis.team_name
            summary['match_readiness_percentage'] = self.team_analysis.match_readiness_score
        
        return summary
    
    def _generate_player_analysis(self) -> List[Dict]:
        """Generate detailed player analysis"""
        return [
            {
                'name': m.player_name,
                'role': m.role,
                'overall_score': m.overall_performance_score,
                'stamina': m.stamina_level,
                'distance_covered': m.total_distance_covered,
                'avg_speed': m.average_speed,
                'batting_score': m.batting_technique_score,
                'bowling_score': m.bowling_technique_score,
                'impact_rating': m.match_impact_rating,
            }
            for m in self.player_metrics.values()
        ]
    
    def _generate_team_analysis(self) -> Dict:
        """Generate team analysis"""
        if not self.team_analysis:
            return {}
        
        return {
            'team': self.team_analysis.team_name,
            'cohesion_score': self.team_analysis.team_cohesion_score,
            'overall_intensity': self.team_analysis.overall_intensity,
            'match_readiness': self.team_analysis.match_readiness_score,
            'key_performers': self.team_analysis.key_performers,
            'improvement_areas': self.team_analysis.areas_for_improvement,
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on performance analysis"""
        recommendations = []
        
        if not self.team_analysis:
            return recommendations
        
        # Recommendation 1: Key performers
        if self.team_analysis.key_performers:
            recommendations.append(
                f"🌟 Leverage {self.team_analysis.key_performers[0]}'s form - "
                "they are the top performer"
            )
        
        # Recommendation 2: Areas for improvement
        if self.team_analysis.areas_for_improvement:
            recommendations.append(
                f"🔧 Focus on: {self.team_analysis.areas_for_improvement[0]} - "
                "this is a critical improvement area"
            )
        
        # Recommendation 3: Match readiness
        if self.team_analysis.match_readiness_score > 85:
            recommendations.append(
                "✅ Team is match-ready! High confidence for upcoming match"
            )
        elif self.team_analysis.match_readiness_score > 70:
            recommendations.append(
                "⚡ Team is reasonably prepared. Minor adjustments in technique needed"
            )
        else:
            recommendations.append(
                "⚠️ Team needs more practice. Focus on core techniques and fitness"
            )
        
        # Recommendation 4: Team cohesion
        if self.team_analysis.team_cohesion_score > 80:
            recommendations.append(
                "🤝 Excellent team cohesion - players are well-synchronized"
            )
        else:
            recommendations.append(
                "🎯 Work on team coordination - improve synchronized movement patterns"
            )
        
        return recommendations
    
    def __repr__(self) -> str:
        return f"PerformanceAnalyzer(players={len(self.player_metrics)}, team={self.team_analysis.team_name if self.team_analysis else 'None'})"


# Example usage
if __name__ == "__main__":
    analyzer = PerformanceAnalyzer()
    print("📊 Performance Analyzer Module Loaded")
    print("Use PerformanceAnalyzer to analyze player and team performance")

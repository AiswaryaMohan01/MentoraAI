"""
Indexing Logger - Tracks each stage of progressive indexing
"""

import logging
from datetime import datetime
from typing import Optional

class IndexingLogger:
    """Centralized logger for progressive indexing with material_id tracking"""
    
    def __init__(self, material_id: int, file_name: str):
        self.material_id = material_id
        self.file_name = file_name
        self.stages = {}
        
    def log_stage_start(self, stage_name: str):
        """Log the start of a processing stage"""
        self.stages[stage_name] = {'start': datetime.now(), 'status': 'processing'}
        print(f"[M{self.material_id}] [{stage_name}] STARTED")
        
    def log_stage_success(self, stage_name: str, details: str = ""):
        """Log successful completion of a stage"""
        if stage_name in self.stages:
            duration = (datetime.now() - self.stages[stage_name]['start']).total_seconds()
            self.stages[stage_name]['status'] = 'success'
            self.stages[stage_name]['duration'] = duration
            msg = f"[M{self.material_id}] [{stage_name}] SUCCESS ({duration:.1f}s)"
            if details:
                msg += f" - {details}"
            print(msg)
        
    def log_stage_failure(self, stage_name: str, error: Exception):
        """Log failure of a processing stage"""
        if stage_name in self.stages:
            duration = (datetime.now() - self.stages[stage_name]['start']).total_seconds()
            self.stages[stage_name]['status'] = 'failed'
            self.stages[stage_name]['duration'] = duration
            self.stages[stage_name]['error'] = str(error)
        
        error_msg = str(error)
        print(f"[M{self.material_id}] [{stage_name}] FAILED - {error_msg}")
        
    def log_validation(self, check_name: str, passed: bool, details: str = ""):
        """Log validation results"""
        status = "PASS" if passed else "FAIL"
        msg = f"[M{self.material_id}] [VALIDATION] {check_name} {status}"
        if details:
            msg += f" - {details}"
        print(msg)
        
    def log_progress(self, current: int, total: int, percentage: int):
        """Log progress updates"""
        if current % 50 == 0 or current == total:  # Log every 50 chunks or at end
            print(f"[M{self.material_id}] [PROGRESS] {current}/{total} chunks ({percentage}%)")
    
    def get_summary(self) -> dict:
        """Get summary of all stages"""
        return {
            'material_id': self.material_id,
            'file_name': self.file_name,
            'stages': self.stages
        }

"""
Main Runner Script for Mercor Airtable Exercise
Orchestrates the complete workflow: compression, shortlisting, and LLM evaluation
"""

import logging
import sys
import argparse
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('mercor_automation.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def run_compression():
    """Run the JSON compression script"""
    logger.info("=== Starting JSON Compression ===")
    try:
        # Import and run compression script
        from compress_json import main as compress_main
        compress_main()
        logger.info("✅ JSON compression completed successfully")
        return True
    except Exception as e:
        logger.error(f"❌ JSON compression failed: {e}")
        return False

def run_shortlisting():
    """Run the shortlisting automation script"""
    logger.info("=== Starting Shortlisting Automation ===")
    try:
        # Import and run shortlisting script
        from shortlist_automation import main as shortlist_main
        shortlist_main()
        logger.info("✅ Shortlisting automation completed successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Shortlisting automation failed: {e}")
        return False

def run_llm_evaluation():
    """Run the LLM evaluation script"""
    logger.info("=== Starting LLM Evaluation ===")
    try:
        # Import and run LLM evaluation script
        from llm_evaluation import main as llm_main
        llm_main()
        logger.info("✅ LLM evaluation completed successfully")
        return True
    except Exception as e:
        logger.error(f"❌ LLM evaluation failed: {e}")
        return False

def run_decompression():
    """Run the JSON decompression script"""
    logger.info("=== Starting JSON Decompression ===")
    try:
        # Import and run decompression script
        from decompress_json import main as decompress_main
        decompress_main()
        logger.info("✅ JSON decompression completed successfully")
        return True
    except Exception as e:
        logger.error(f"❌ JSON decompression failed: {e}")
        return False

def run_full_pipeline():
    """Run the complete automation pipeline"""
    logger.info(f"🚀 Starting Mercor Automation Pipeline at {datetime.now()}")
    
    pipeline_steps = [
        ("Compression", run_compression),
        ("Shortlisting", run_shortlisting),
        ("LLM Evaluation", run_llm_evaluation)
    ]
    
    results = {}
    overall_success = True
    
    for step_name, step_function in pipeline_steps:
        logger.info(f"\n{'='*50}")
        logger.info(f"Step: {step_name}")
        logger.info(f"{'='*50}")
        
        success = step_function()
        results[step_name] = success
        
        if not success:
            overall_success = False
            logger.error(f"❌ Pipeline stopped due to failure in {step_name}")
            break
        
        logger.info(f"✅ {step_name} completed successfully")
    
    # Print final results
    logger.info(f"\n{'='*60}")
    logger.info("🎯 PIPELINE EXECUTION SUMMARY")
    logger.info(f"{'='*60}")
    
    for step_name, success in results.items():
        status = "✅ SUCCESS" if success else "❌ FAILED"
        logger.info(f"{step_name:<20}: {status}")
    
    logger.info(f"\nOverall Status: {'✅ SUCCESS' if overall_success else '❌ FAILED'}")
    logger.info(f"Completed at: {datetime.now()}")
    
    return overall_success

def main():
    """Main entry point with command-line interface"""
    parser = argparse.ArgumentParser(description="Mercor Airtable Automation System")
    parser.add_argument(
        'action',
        choices=['compress', 'decompress', 'shortlist', 'llm', 'full'],
        help='Action to perform'
    )
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='Set logging level'
    )
    
    args = parser.parse_args()
    
    # Set logging level
    logging.getLogger().setLevel(getattr(logging, args.log_level))
    
    logger.info(f"🚀 Mercor Automation System - Action: {args.action}")
    logger.info(f"Started at: {datetime.now()}")
    
    success = False
    
    try:
        if args.action == 'compress':
            success = run_compression()
        elif args.action == 'decompress':
            success = run_decompression()
        elif args.action == 'shortlist':
            success = run_shortlisting()
        elif args.action == 'llm':
            success = run_llm_evaluation()
        elif args.action == 'full':
            success = run_full_pipeline()
        
        if success:
            logger.info(f"🎉 Action '{args.action}' completed successfully!")
            sys.exit(0)
        else:
            logger.error(f"💥 Action '{args.action}' failed!")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("⏹️  Process interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"💥 Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
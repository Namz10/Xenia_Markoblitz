import argparse
import json
import os
import sys
from pathlib import Path
from synthesis.outreach_engine import OutreachEngine

def main():
    parser = argparse.ArgumentParser(description="Generate outreach from a persona JSON file.")
    parser.add_argument("--input", required=True, help="Path to the persona JSON file.")
    parser.add_argument("--pretty", action="store_true", help="Pretty print the output.")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: File not found: {args.input}")
        sys.exit(1)

    try:
        with open(input_path, "r", encoding="utf-8") as f:
            persona = json.load(f)
    except Exception as e:
        print(f"Error reading JSON: {e}")
        sys.exit(1)

    engine = OutreachEngine()
    result = engine.generate(persona)

    if not result["success"]:
        print("\n[!] Outreach generation failed")
        print(f"Reason: {result['error']}")
        if "missing_signals" in result:
            print(f"Missing signals: {', '.join(result['missing_signals'])}")
        sys.exit(1)

    if args.pretty:
        print("\n" + "="*72)
        print("  GENERATED OUTREACH MESSAGE")
        print("="*72)
        print(result["outreach_message"])
        print("\n" + "="*72)
        print("  REASONING SUMMARY")
        print("="*72)
        for point in result["reasoning_summary"]:
            print(f"• {point}")
        print("="*72 + "\n")
    else:
        print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()

"""Optional pipeline runner (the Flask entry point is app.py).

    python main.py                          # synthetic demo data
    python main.py --wav-dir path/to/mimii  # real WAV recordings
    python main.py --features-csv my.csv    # pre-extracted features
"""
from analysis.pipeline import main

if __name__ == "__main__":
    main()

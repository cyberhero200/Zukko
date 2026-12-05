import os
import tempfile

# Keep tests away from the real ~/.zukko (memory, config, notes).
os.environ.setdefault("ZUKKO_HOME", tempfile.mkdtemp(prefix="zukko-test-"))

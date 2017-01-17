
class KrunEntry implements BaseKrunEntry {
  static { spectralnorm.init(); } // force class to be loaded

  public long run_iter(int param, long checksum) {
     checksum = spectralnorm.runIter(param, checksum);
     return Math.abs(checksum) % 12345677;
  }
}

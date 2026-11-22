export interface SeriesPoint {
  /** Position in the series, used as the hidden x axis. */
  i: number;
  v: number;
}

/** One point per price, in series order; never sorted. */
export function toSeriesPoints(series: number[]): SeriesPoint[] {
  return series.map((v, i) => ({ i, v }));
}

/**
 * Hex grid utility functions for converting between coordinate systems.
 * Uses axial coordinates (q, r) internally.
 * See: https://www.redblobgames.com/grids/hexagons/
 */

export interface Point {
  x: number;
  y: number;
}

export interface HexCoord {
  q: number;
  r: number;
}

// Hex size (radius from center to corner)
export const HEX_SIZE = 50;

// Spacing between hexes
export const HEX_SPACING = 2;

/**
 * Convert axial coordinates to pixel position (pointy-top hexes).
 */
export function hexToPixel(q: number, r: number, size: number = HEX_SIZE): Point {
  const x = size * (Math.sqrt(3) * q + (Math.sqrt(3) / 2) * r);
  const y = size * ((3 / 2) * r);
  return { x, y };
}

/**
 * Convert pixel position to axial coordinates.
 */
export function pixelToHex(x: number, y: number, size: number = HEX_SIZE): HexCoord {
  const q = ((Math.sqrt(3) / 3) * x - (1 / 3) * y) / size;
  const r = ((2 / 3) * y) / size;
  return hexRound(q, r);
}

/**
 * Round floating point hex coordinates to the nearest hex.
 */
export function hexRound(q: number, r: number): HexCoord {
  const s = -q - r;

  let rQ = Math.round(q);
  let rR = Math.round(r);
  const rS = Math.round(s);

  const qDiff = Math.abs(rQ - q);
  const rDiff = Math.abs(rR - r);
  const sDiff = Math.abs(rS - s);

  if (qDiff > rDiff && qDiff > sDiff) {
    rQ = -rR - rS;
  } else if (rDiff > sDiff) {
    rR = -rQ - rS;
  }

  return { q: rQ, r: rR };
}

/**
 * Get the 6 corner points of a hex in pixel coordinates.
 */
export function hexCorners(
  centerX: number,
  centerY: number,
  size: number = HEX_SIZE
): Point[] {
  const corners: Point[] = [];
  for (let i = 0; i < 6; i++) {
    const angle = (Math.PI / 3) * i - Math.PI / 6; // Pointy-top
    corners.push({
      x: centerX + size * Math.cos(angle),
      y: centerY + size * Math.sin(angle),
    });
  }
  return corners;
}

/**
 * Convert hex corners to SVG polygon points string.
 */
export function hexPolygonPoints(
  centerX: number,
  centerY: number,
  size: number = HEX_SIZE
): string {
  const corners = hexCorners(centerX, centerY, size);
  return corners.map((c) => `${c.x},${c.y}`).join(" ");
}

/**
 * Get the pixel position of a vertex (corner) on a hex.
 * Direction 0 is the top vertex, going clockwise.
 */
export function vertexPosition(
  hexQ: number,
  hexR: number,
  direction: number,
  size: number = HEX_SIZE
): Point {
  const center = hexToPixel(hexQ, hexR, size);
  const corners = hexCorners(center.x, center.y, size);
  return corners[direction % 6];
}

/**
 * Get the pixel position of an edge (midpoint) on a hex.
 * Direction 0 is the top-right edge, going clockwise.
 */
export function edgePosition(
  hexQ: number,
  hexR: number,
  direction: number,
  size: number = HEX_SIZE
): Point {
  const center = hexToPixel(hexQ, hexR, size);
  const corners = hexCorners(center.x, center.y, size);
  const i = direction % 6;
  const j = (i + 1) % 6;
  return {
    x: (corners[i].x + corners[j].x) / 2,
    y: (corners[i].y + corners[j].y) / 2,
  };
}

/**
 * Get neighboring hex coordinates.
 */
export function hexNeighbors(q: number, r: number): HexCoord[] {
  const directions: [number, number][] = [
    [1, 0],
    [1, -1],
    [0, -1],
    [-1, 0],
    [-1, 1],
    [0, 1],
  ];
  return directions.map(([dq, dr]) => ({ q: q + dq, r: r + dr }));
}

/**
 * Calculate distance between two hexes.
 */
export function hexDistance(
  q1: number,
  r1: number,
  q2: number,
  r2: number
): number {
  return (Math.abs(q1 - q2) + Math.abs(q1 + r1 - q2 - r2) + Math.abs(r1 - r2)) / 2;
}

/**
 * Get bounding box for a set of hex coordinates.
 */
export function getBoardBounds(
  hexes: HexCoord[],
  size: number = HEX_SIZE
): { minX: number; minY: number; maxX: number; maxY: number } {
  if (hexes.length === 0) {
    return { minX: 0, minY: 0, maxX: 0, maxY: 0 };
  }

  let minX = Infinity;
  let minY = Infinity;
  let maxX = -Infinity;
  let maxY = -Infinity;

  for (const hex of hexes) {
    const center = hexToPixel(hex.q, hex.r, size);
    const corners = hexCorners(center.x, center.y, size);

    for (const corner of corners) {
      minX = Math.min(minX, corner.x);
      minY = Math.min(minY, corner.y);
      maxX = Math.max(maxX, corner.x);
      maxY = Math.max(maxY, corner.y);
    }
  }

  return { minX, minY, maxX, maxY };
}

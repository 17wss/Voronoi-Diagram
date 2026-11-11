// User's reference Voronoi implementation in JavaScript

function drawText(ctx, s, font, x, y) {
  ctx.font = font;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(s, x, y);
}
function getLinearP(pos, vector) {
  return [vector[1], -vector[0], -pos[0] * vector[1] + pos[1] * vector[0]];
}
function intersection(linearP0, linearP1) {
  var d = linearP0[0] * linearP1[1] - linearP1[0] * linearP0[1];
  if (d === 0) {
    return;
  }
  var x = (linearP1[2] * linearP0[1] - linearP0[2] * linearP1[1]) / d;
  var y = (linearP0[2] * linearP1[0] - linearP1[2] * linearP0[0]) / d;
  return [x, y];
}

function getCircumcentre(pos0, pos1, pos2) {
  var c = getCenter(pos0, pos1);
  var v = getNormal(pos0, pos1);
  var lp0 = getLinearP(c, v);
  c = getCenter(pos1, pos2);
  v = getNormal(pos1, pos2);
  var lp1 = getLinearP(c, v);
  return intersection(lp0, lp1);
}

function getDistance(pos0, pos1) {
  return getVectorLength(getVector(pos0, pos1));
}
function getNormal(pos0, pos1) {
  return [-(pos1[1] - pos0[1]), pos1[0] - pos0[0]];
}
function pushVector(pos, vector) {
  return [pos[0] + vector[0], pos[1] + vector[1]];
}
function getVector(pos0, pos1) {
  return [pos1[0] - pos0[0], pos1[1] - pos0[1]];
}
function getVectorLength(vector) {
  return Math.sqrt(vector[0] * vector[0] + vector[1] * vector[1]);
}
function getCenter(pos0, pos1) {
  return [(pos1[0] + pos0[0]) * 0.5, (pos1[1] + pos0[1]) * 0.5];
}
function cross(pos0, pos1, pos2) {
  return (pos0[0] - pos1[0]) * (pos2[1] - pos1[1]) - (pos2[0] - pos1[0]) * (pos0[1] - pos1[1]);
}

function turnVector(vector) {
  var temp = vector[0];
  vector[0] = -vector[1];
  vector[1] = temp;
  return vector;
}
function reverseVector(vector) {
  vector[0] *= -1;
  vector[1] *= -1;
  return vector;
}
function scaleVector(vector, scale) {
  vector[0] *= scale;
  vector[1] *= scale;
  return vector;
}
function normalize(vector) {
  return scaleVector(vector, 1 / getVectorLength(vector));
}
function edgeInside(pos, bound) {
  return pos[0] >= bound.l && pos[0] <= bound.r && pos[1] >= bound.t && pos[1] <= bound.b;
}
function edgeIntersection(pos, vector, bound) {
  var num;
  if (vector[1] < 0) {
    if (pos[1] >= bound.t) {
      num = pos[0] + (vector[0] * (bound.t - pos[1])) / vector[1];
      if (num >= bound.l && num <= bound.r) {
        return { pos: [num, bound.t], type: 0 };
      }
    }
  } else if (vector[1] > 0) {
    if (pos[1] <= bound.b) {
      num = pos[0] + (vector[0] * (bound.b - pos[1])) / vector[1];
      if (num >= bound.l && num <= bound.r) {
        return { pos: [num, bound.b], type: 2 };
      }
    }
  }
  if (vector[0] < 0) {
    if (pos[0] >= bound.l) {
      num = pos[1] + (vector[1] * (bound.l - pos[0])) / vector[0];
      if (num >= bound.t && num <= bound.b) {
        return { pos: [bound.l, num], type: 3 };
      }
    }
  } else if (vector[0] > 0) {
    if (pos[0] <= bound.r) {
      num = pos[1] + (vector[1] * (bound.r - pos[0])) / vector[0];
      if (num >= bound.t && num <= bound.b) {
        return { pos: [bound.r, num], type: 1 };
      }
    }
  }
}

function aabbHit(rect0, rect1) {
  return (
    rect0.getL() <= rect1.getR() &&
    rect0.getR() >= rect1.getL() &&
    rect0.getT() <= rect1.getB() &&
    rect0.getB() >= rect1.getT()
  );
}

function lineToRect(pos0, pos1) {
  var xMin, xMax, yMin, yMax, bool;
  bool = pos0[0] < pos1[0];
  xMin = bool ? pos0[0] : pos1[0];
  xMax = bool ? pos1[0] : pos0[0];
  bool = pos0[1] < pos1[1];
  yMin = bool ? pos0[1] : pos1[1];
  yMax = bool ? pos1[1] : pos0[1];
  return new Rect(xMin, yMin, xMax - xMin, yMax - yMin);
}

function Bound(l, t, r, b) {
  this.l = l;
  this.t = t;
  this.r = r;
  this.b = b;
}
function Rect(x, y, width, height) {
  this.x = x;
  this.y = y;
  this.width = width;
  this.height = height;
  this.getLT = function () {
    return [this.x, this.y];
  };
  this.getLB = function () {
    return [this.x, this.y + this.height];
  };
  this.getRT = function () {
    return [this.x + this.width, this.y];
  };
  this.getRB = function () {
    return [this.x + this.width, this.y + this.height];
  };
  this.getT = function () {
    return this.y;
  };
  this.getB = function () {
    return this.y + this.height;
  };
  this.getL = function () {
    return this.x;
  };
  this.getR = function () {
    return this.x + this.width;
  };
  this.toBound = function () {
    return new Bound(this.getL(), this.getT(), this.getR(), this.getB());
  };
}

function getRad(pos0, pos1) {
  return Math.atan2(pos1[1] - pos0[1], pos1[0] - pos0[0]);
}

function getTriangleData(posList, i0, i1, i2) {
  var circumcentre = getCircumcentre(posList[i0], posList[i1], posList[i2]);
  if (circumcentre) {
    return {
      points: [i0, i1, i2],
      circumcentre: circumcentre,
      radius: getDistance(circumcentre, posList[i0]),
      bool: true,
    };
  }
}

function triangulationCreate(posList) {
  var triangleList = [];
  var triangleList01 = [];
  var shell = [];
  var shapeBool = false;
  var i, j, k, len;

  var posList01 = posList.map(function (el, i) {
    return i;
  });
  posList01.sort(function (a, b) {
    return posList[a][0] - posList[b][0] || posList[a][1] - posList[b][1];
  });

  var pos0, startIndex, endIndex, i0, i1, list, items;
  var prevPos;
  for (k = 0; k < posList01.length; k++) {
    pos0 = posList[posList01[k]];

    if (prevPos) {
      if (prevPos[0] === pos0[0] && prevPos[1] === pos0[1]) {
        continue;
      }
    }
    prevPos = pos0;

    if (shapeBool) {
      items = [];

      for (i = 0, len = shell.length; i < len; i++) {
        i0 = shell[i].i;
        i1 = shell[(i + 1) % len].i;
        if (cross(pos0, posList[i0], posList[i1]) > 0) {
          if (items.indexOf(i0) == -1) {
            items.push(i0);
          }
          if (items.indexOf(i1) == -1) {
            items.push(i1);
          }
          shell[i].b = true;
        } else {
          shell[i].b = false;
        }
      }

      startIndex = shell.findIndex(function (el, i, array) {
        return !el.b && array[(i + 1) % array.length].b;
      });

      endIndex = shell.findIndex(function (el, i, array) {
        return el.b && !array[(i + 1) % array.length].b;
      });

      startIndex = (startIndex + 1) % shell.length;
      endIndex = (endIndex + 1) % shell.length;

      if (startIndex <= endIndex) {
        shell.splice(startIndex + 1, endIndex - startIndex - 1, { i: posList01[k], b: false });
      } else {
        shell.splice(startIndex + 1, shell.length - startIndex - 1, { i: posList01[k], b: false });
        shell.splice(0, endIndex);
        startIndex -= endIndex;
      }

      triangleList.forEach(function (el) {
        if (el.bool) {
          if (pos0[0] > el.circumcentre[0] + el.radius) {
            el.bool = false;
            triangleList01.push(el);
          }
        }
      });

      triangleList = triangleList.filter(function (el) {
        if (!el.bool) {
          return false;
        }
        if (Math.abs(pos0[1] - el.circumcentre[1]) > el.radius) {
          return true;
        }
        if (getDistance(pos0, el.circumcentre) <= el.radius) {
          el.points.forEach(function (pointIndex) {
            if (items.indexOf(pointIndex) == -1) {
              items.push(pointIndex);
            }
          });
          return false;
        }
        return true;
      });

      list = [];
      for (i = 0, len = items.length; i < len; i++) {
        list.push({ i: items[i], a: getRad(pos0, posList[items[i]]), b: shell[startIndex].i !== items[i] });
      }
      list.sort(function (a, b) {
        return a.a - b.a;
      });

      list.forEach(function (el, i, array) {
        if (el.b) {
          i1 = array[(i + 1) % array.length].i;
          triangleList.push(getTriangleData(posList, posList01[k], el.i, i1));
        }
      });
    } else {
      if (k < 2 || cross(pos0, posList[posList01[0]], posList[posList01[1]]) === 0) {
        shell.push({ i: posList01[k], b: false });
      } else {
        shapeBool = true;

        list = [];
        for (i = 0, len = shell.length; i < len; i++) {
          list.push({ i: i, a: getRad(pos0, posList[shell[i].i]) });
        }
        list.sort(function (a, b) {
          return a.a - b.a;
        });

        shell = list.map(function (el, i, array) {
          return shell[el.i];
        });

        list.forEach(function (el, i, array) {
          i1 = array[(i + 1) % array.length].i;
          if (cross(pos0, posList[posList01[el.i]], posList[posList01[i1]]) < 0) {
            triangleList.push(getTriangleData(posList, posList01[k], posList01[el.i], posList01[i1]));
          } else {
            shell.splice(i + 1, 0, { i: posList01[k], b: false });
          }
        });
      }
    }
  }
  if (!shapeBool && shell.length > 2) {
    i0 = shell[0].i;
    i1 = shell[1].i;
    var lp = getLinearP(posList[i0], getNormal(posList[i0], posList[i1]));
    list = [];
    var item;
    for (i = 0, len = shell.length; i < len; i++) {
      item = posList[shell[i].i];
      list.push({ i: i, aaa: item[0] * lp[0] + item[1] * lp[1] + lp[2] });
    }
    list.sort(function (a, b) {
      return a.aaa - b.aaa;
    });
    shell = list.map(function (el) {
      return shell[el.i];
    });
  }

  triangleList = triangleList.concat(triangleList01);
  shell = shell.map(function (el) {
    return el.i;
  });
  return { triangleList: triangleList, shell: shell };
}

function voronoiCreate(posList, triangleList, shell, mainRect) {
  if (posList.length <= 0) {
    return [];
  }
  var borderPos = [mainRect.getLT(), mainRect.getRT(), mainRect.getRB(), mainRect.getLB()];
  if (posList.length <= 1) {
    return [borderPos];
  }
  if (mainRect) {
    var mainBound = mainRect.toBound();
  }
  var polygonList = [];
  var polygonPosList = [];

  for (k = 0; k < posList.length; k++) {
    polygonList[k] = { points: [], unclose: false, r: 0 };
  }
  var i, j, k, len;
  var i0, i1, p, xx, yy, r, v, pp, pos0, list, start, triangleIndex;
  var countIndex = 0;
  var shapeBool = triangleList.length !== 0;

  for (i = 0, len = shell.length - (shapeBool ? 0 : 1); i < len; i++) {
    i0 = shell[i];
    i1 = shell[(i + 1) % shell.length];
    if (shapeBool) {
      triangleIndex = triangleList.findIndex(function (el) {
        return (
          (i0 === el.points[0] && i1 === el.points[1]) ||
          (i0 === el.points[1] && i1 === el.points[2]) ||
          (i0 === el.points[2] && i1 === el.points[0])
        );
      });
      p = triangleList[triangleIndex].circumcentre;
    } else {
      p = getCenter(posList[i0], posList[i1]);
    }
    if (mainRect) {
      xx = Math.abs(p[0] - mainBound.l) > Math.abs(p[0] - mainBound.r) ? mainBound.l : mainBound.r;
      yy = Math.abs(p[1] - mainBound.t) > Math.abs(p[1] - mainBound.b) ? mainBound.t : mainBound.b;

      v = getNormal(posList[i1], posList[i0]);
      scaleVector(v, getDistance(p, [xx, yy]) / getVectorLength(v));
    } else {
      v = getNormal(posList[i1], posList[i0]);
    }

    pp = pushVector(p, v);
    polygonPosList.push({ p: pp, b: false });
    polygonList[i0].unclose = true;
    polygonList[i0].points.push({ i: countIndex, start: true });
    polygonList[i1].points.push({ i: countIndex, start: false });
    countIndex++;

    if (!shapeBool) {
      reverseVector(v);
      pp = pushVector(p, v);
      polygonPosList.push({ p: pp, b: false });
      polygonList[i1].unclose = true;
      polygonList[i0].points.push({ i: countIndex, start: false });
      polygonList[i1].points.push({ i: countIndex, start: true });
      countIndex++;
    }
  }

  triangleList.forEach(function (el) {
    polygonPosList.push({ p: el.circumcentre, b: mainRect ? edgeInside(el.circumcentre, mainBound) : false });
    el.points.forEach(function (pointIndex) {
      if (el.radius > polygonList[pointIndex].r) {
        polygonList[pointIndex].r = el.radius;
      }
      polygonList[pointIndex].points.push({ i: countIndex, start: false });
    });
    countIndex++;
  });

  for (k = 0; k < posList.length; k++) {
    if (polygonList[k].points.length) {
      pos0 = posList[k];
      list = polygonList[k].points.map(function (el, i) {
        return { i: i, a: getRad(pos0, polygonPosList[el.i].p) };
      });
      list.sort(function (a, b) {
        return a.a - b.a;
      });

      if (polygonList[k].unclose) {
        start = list.findIndex(function (el) {
          return polygonList[k].points[el.i].start;
        });
        polygonList[k].points = list.map(function (el, i, array) {
          return polygonList[k].points[array[(i + start) % array.length].i];
        });
      } else {
        polygonList[k].points = list.map(function (el, i, array) {
          return polygonList[k].points[el.i];
        });
      }
    }
  }
  if (!mainRect) {
    return polygonList.map(function (polygon) {
      return polygon.points.map(function (el) {
        return polygonPosList[el.i].p;
      });
    });
  }

  var polygonListShow = [];
  var borderPosI, polygon, uncloseBool, pos1, pos2;
  for (k = 0; k < polygonList.length; k++) {
    if (polygonList[k].points.length) {
      if (
        !polygonList[k].unclose &&
        posList[k][0] - polygonList[k].r >= mainBound.l &&
        posList[k][0] + polygonList[k].r <= mainBound.r &&
        posList[k][1] - polygonList[k].r >= mainBound.t &&
        posList[k][1] + polygonList[k].r <= mainBound.b
      ) {
        polygonListShow[k] = polygonList[k].points.map(function (el) {
          return polygonPosList[el.i].p;
        });
      } else {
        borderPosI = [];
        for (i = 0; i < 4; i++) {
          borderPosI[i] = [];
        }
        polygon = polygonList[k].points;
        uncloseBool = polygonList[k].unclose;
        start = -1;
        for (i = 0, len = polygon.length - (uncloseBool ? 1 : 0); i < len; i++) {
          pos1 = polygonPosList[polygon[i].i];
          pos2 = polygonPosList[polygon[(i + 1) % polygon.length].i];
          if (!pos1.b || !pos2.b) {
            if (aabbHit(lineToRect(pos1.p, pos2.p), mainRect)) {
              v = getVector(pos1.p, pos2.p);
              if (!pos2.b) {
                pp = edgeIntersection(pos1.p, v, mainBound);
                if (pp) {
                  if (start === -1) {
                    start = pp.type;
                  }
                  borderPosI[pp.type].unshift({ p: pp.pos, i: i + 1 });
                }
              }
              if (!pos1.b) {
                pp = edgeIntersection(pos2.p, reverseVector(v), mainBound);
                if (pp) {
                  borderPosI[pp.type].push({ p: pp.pos, i: i + 1 });
                }
              }
            }
          }
        }

        var points = [];
        if (start !== -1) {
          var polygonActive = true;
          var data, index;
          for (i = 0; i < 5; i++) {
            index = (i + start) % 4;
            if (borderPosI[index].length === 0) {
              if (!polygonActive) {
                points.push(borderPos[index]);
              }
            } else {
              if (!polygonActive) {
                points.push(borderPos[index]);
              } else if (i !== 0) {
                if (data && data.i !== borderPosI[index][0].i) {
                  len = borderPosI[index][0].i + (!uncloseBool && borderPosI[index][0].i < data.i ? polygon.length : 0);
                  for (j = data.i; j < len; j++) {
                    i0 = polygon[j % polygon.length].i;
                    points.push(polygonPosList[i0].p);
                  }
                }
              }
              if (i !== 4) {
                data = borderPosI[index][0];
                points.push(data.p);
                if (borderPosI[index].length === 2) {
                  data = borderPosI[index][1];
                  points.push(data.p);
                } else {
                  polygonActive = !polygonActive;
                }
              }
            }
          }
        } else {
          var bool = polygon.some(function (el) {
            return polygonPosList[el.i].b;
          });
          if (!bool) {
            var lp;
            var bool0 = true;

            for (i = 0, len = polygon.length - (uncloseBool ? 1 : 0); i < len; i++) {
              i0 = polygon[i].i;
              i1 = polygon[(i + 1) % polygon.length].i;
              lp = getLinearP(polygonPosList[i0].p, getVector(polygonPosList[i0].p, polygonPosList[i1].p));
              if (borderPos[0][0] * lp[0] + borderPos[0][1] * lp[1] + lp[2] > 0) {
                bool0 = false;
                break;
              }
            }
            if (bool0) {
              borderPos.forEach(function (el) {
                points.push(el);
              });
            }
          } else if (!uncloseBool) {
            polygon.forEach(function (el) {
              points.push(polygonPosList[el.i].p);
            });
          }
        }
        polygonListShow[k] = points;
      }
    } else {
      polygonListShow[k] = [];
    }
  }
  return polygonListShow;
}

// Helper to extract interior Voronoi edges from polygon cells:
// A Voronoi edge is a segment shared by two polygons (or bordering between two cells)
// excluding the canvas borders (x=0, x=600, y=0, y=600).
function extractVoronoiEdges(posList, mainRect) {
  var tData = triangulationCreate(posList);
  var polys = voronoiCreate(posList, tData.triangleList, tData.shell, mainRect);
  var bound = mainRect.toBound();

  function isOnBound(p1, p2) {
    if (Math.abs(p1[0] - bound.l) < 0.1 && Math.abs(p2[0] - bound.l) < 0.1) return true;
    if (Math.abs(p1[0] - bound.r) < 0.1 && Math.abs(p2[0] - bound.r) < 0.1) return true;
    if (Math.abs(p1[1] - bound.t) < 0.1 && Math.abs(p2[1] - bound.t) < 0.1) return true;
    if (Math.abs(p1[1] - bound.b) < 0.1 && Math.abs(p2[1] - bound.b) < 0.1) return true;
    return false;
  }

  var rawEdges = [];
  polys.forEach(function(poly) {
    for (var i = 0; i < poly.length; i++) {
      var p1 = poly[i];
      var p2 = poly[(i + 1) % poly.length];
      if (Math.hypot(p1[0] - p2[0], p1[1] - p2[1]) < 0.5) continue;
      if (isOnBound(p1, p2)) continue; // ignore canvas border edges

      // Normalize edge endpoints (x1 <= x2)
      var x1 = Math.round(p1[0]);
      var y1 = Math.round(p1[1]);
      var x2 = Math.round(p2[0]);
      var y2 = Math.round(p2[1]);
      if (x1 > x2 || (x1 === x2 && y1 > y2)) {
        var tx = x1; var ty = y1;
        x1 = x2; y1 = y2;
        x2 = tx; y2 = ty;
      }
      rawEdges.push([x1, y1, x2, y2]);
    }
  });

  // Deduplicate edges
  var edgeMap = {};
  rawEdges.forEach(function(e) {
    var key = e.join(",");
    edgeMap[key] = e;
  });

  var uniqueEdges = Object.values(edgeMap);
  uniqueEdges.sort(function(a, b) {
    return a[0] - b[0] || a[1] - b[1] || a[2] - b[2] || a[3] - b[3];
  });

  return {
    triangles: tData.triangleList.length,
    shell: tData.shell,
    edges: uniqueEdges,
    polygons: polys
  };
}

// CLI handler: accept JSON points on stdin or file
if (require.main === module) {
  var fs = require('fs');
  var input = fs.readFileSync(0, 'utf-8');
  var data = JSON.parse(input);
  var rect = new Rect(0, 0, 600, 600);
  var result = extractVoronoiEdges(data, rect);
  console.log(JSON.stringify(result));
}

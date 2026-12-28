/* makes stars.js from the open star data of d3-celestial (BSD): [ra, dec, mag, colour] and the lines of the constellations */
const D=__dirname+'/../b/node_modules/d3-celestial/data/',fs=require('fs'),J=f=>JSON.parse(fs.readFileSync(D+f));
const s=[];for(const f of J('stars.6.json').features){const[r,d]=f.geometry.coordinates,m=f.properties.mag;if(d<-48.5||m>5.6)continue;s.push(+r.toFixed(1),+d.toFixed(1),+m.toFixed(1),+Math.max(-.3,Math.min(2,f.properties.bv||.6)).toFixed(1))}
const l=[];for(const f of J('constellations.lines.json').features)for(const p of f.geometry.coordinates)for(let i=1;i<p.length;i++)if(p[i][1]>-48)l.push(...p[i-1].map(x=>+x.toFixed(1)),...p[i].map(x=>+x.toFixed(1)));
const n=J('constellations.json').features.filter(f=>f.properties.rank==='1'&&f.geometry.coordinates[1]>-35).map(f=>[f.properties.en||f.properties.name,...f.geometry.coordinates.map(x=>+x.toFixed(1))]);
fs.writeFileSync(__dirname+'/stars.js',`export const S=${JSON.stringify(s)},L=${JSON.stringify(l)},K=${JSON.stringify(n)};`);console.log(s.length/4,l.length/4,n.length,n.slice(0,6),fs.statSync(__dirname+'/stars.js').size)

/* Runs before the page paints, so the right season shows from the first frame. */
const KEY='avon-demo-1';
const seasonOf=d=>{const m=d.getMonth()+1;return m===12||m<4?'winter':m<6?'spring':m<9?'summer':'autumn'};
const SEASON=(()=>{let o={};try{o=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){}return o.mySeason||(o.season&&o.season!=='auto'?o.season:seasonOf(new Date()))})();
document.documentElement.dataset.season=SEASON;

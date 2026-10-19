from localsess import *
with local('v-trinket') as s:
    p = s.page
    s.ev("""state.trinkets.unshift({id:'t-old1',kind:'necklace',slot:'necklace',name:'Ash Torc',img:'assets/torc-storm.jpg',rarity:'Common'},{id:'t-old2',kind:'necklace',slot:'necklace',name:"The Gentleman's Charm",img:'assets/torc-storm.jpg',rarity:'Rare'});save()""")
    p.reload(wait_until='load'); p.wait_for_timeout(1500)
    s.mark('migrated', imgs=s.ev("state.trinkets.slice(0,2).map(t=>t.name+' -> '+t.img)"))
    # generated loot: necklaces never use the ring-looking art
    s.mark('engine necklace art', arts=s.ev("""(()=>{const seen={};for(let i=0;i<400;i++){const d=LifeCraftEngine.generateLoot?LifeCraftEngine.generateLoot(state,{difficulty:1}):null;if(d&&d.kind)seen[d.kind+':'+d.img]=1}return Object.keys(seen).filter(k=>/ring|necklace/.test(k))})()"""))
    s.ev("revealRitual(\"The Gentleman's Charm\", 'assets/charm-ward.svg', 'Taken from The Gentleman.', 'YOU SURVIVED', 58, 'Rare')"); p.wait_for_timeout(1500)
    s.shot('v5-charm-reveal')
    s.ev("document.getElementById('modal').hidden=true")
    s.ev("revealRitual('Ash Torc', 'assets/torc-bone.jpg', '+2% Attack', 'THE HORDE BREAKS', 29, 'Common')"); p.wait_for_timeout(1500)
    s.shot('v5-torc-reveal')
    s.mark('broken', b=s.broken_images())

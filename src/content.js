// Menu transcribed from the counter menu board in the photos (prices in ₹).
export const MENU = [
  ['Classics', [['Espresso', 160], ['Americano', 170], ['Cortado', 200], ['Flat white', 200], ['Cappuccino', 200], ['Latte', 200], ['Spanish latte', 220], ['Mocha', 240]]],
  ['Iced & cold brew', [['Iced americano', 190], ['Iced latte', 220], ['House cold coffee', 250], ['Cold brew, straight up', 200], ['Orange cold brew', 220], ['Espresso tonic', 240]]],
  ['Signatures', [['Orange espresso', 230], ['Madagascar', 250], ['Nostalgia', 250], ['Mont Blanc', 270]]],
  ['Matcha & more', [['Iced matcha latte', 320], ['Strawberry matcha', 340], ['Four square hot chocolate', 240], ['V60 pour over', 250]]],
];
// [text, start second] — matched to /audio/barista_line.mp3
export const BARISTA_LINE = [
  ['Your order can only be fulfilled when you visit us in person.', 0],
  ['Thanks for stopping by to experience the store virtually.', 3.3],
  ["We'd love to host you in person!", 6.2],
];
// The cafe's own Google Maps listing
export const MAPS_URL = 'https://www.google.com/maps/place/District+One/@26.85746,81.0013561,17z/data=!3m1!4b1!4m6!3m5!1s0x399be341bc811915:0x4e18437ae02f2c19!8m2!3d26.85746!4d81.0013561';
export const MAPS_EMBED = 'https://maps.google.com/maps?q=26.85746,81.0013561&z=17&output=embed';
// word timings of the line (from speech recognition), used for lip sync
export const BARISTA_WORDS = [
  ['Your', 0.00, 0.22], ['order', 0.22, 0.56], ['can', 0.56, 0.76], ['only', 0.76, 1.08], ['be', 1.08, 1.24], ['fulfilled', 1.24, 1.52], ['when', 1.52, 1.84], ['you', 1.84, 1.96], ['visit', 1.96, 2.24], ['us', 2.24, 2.44], ['in', 2.44, 2.54], ['person', 2.54, 2.82],
  ['Thanks', 3.36, 3.74], ['for', 3.74, 3.92], ['stopping', 3.92, 4.22], ['by', 4.22, 4.44], ['to', 4.44, 4.56], ['experience', 4.56, 5.00], ['the', 5.00, 5.16], ['store', 5.16, 5.38], ['virtually', 5.38, 5.74],
  ["We'd", 6.24, 6.68], ['love', 6.68, 6.92], ['to', 6.92, 7.18], ['host', 7.18, 7.38], ['you', 7.38, 7.54], ['in', 7.54, 7.66], ['person', 7.66, 7.94],
];

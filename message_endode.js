// @@XOR_ENCODED@@
// Encoding: XOR with repeating passkey, hex output (lowercase, 2 chars/byte, no prefix)
// To decode: XOR each byte of the hex string against the passkey bytes, cycling the key
// Key placeholder: replace [0x6c, 0x6c] with the passkey as an array of char codes
//   e.g., for key "abc": [0x61, 0x62, 0x63]
function _xorDecode(hexStr) {
  var key = [0x6c, 0x6c];
  var bytes = [];
  for (var i = 0; i < hexStr.length; i += 2) {
    bytes.push(parseInt(hexStr.substr(i, 2), 16));
  }
  var chars = [];
  for (var j = 0; j < bytes.length; j++) {
    chars.push(String.fromCharCode(bytes[j] ^ key[j % key.length]));
  }
  return chars.join('');
}

var message = _xorDecode("18040901091f1f0d0b095d5e5f58595a5b545555545b5a59585f5e5d0e");

document.addEventListener("DOMContentLoaded", function () {
  document.getElementById("output").textContent = message;
});

const int sensorPin = A0;

const int buzzer = 5;
const int ledRed = 4;
const int ledYellow = 3;
const int ledGreen = 2;

int minValue = 0;      // sensor dry value
int maxValue = 475;    // sensor fully submerged value (CHANGE THIS)

unsigned long previousMillis = 0;
const long blinkInterval = 75;   // speed of blinking (100ms = fast)
bool blinkState = false;

void setup() {
  Serial.begin(9600);
  pinMode(ledRed, OUTPUT);
  pinMode(ledYellow, OUTPUT);
  pinMode(ledGreen, OUTPUT);
  pinMode(buzzer, OUTPUT);
}

void loop() {
  int sensorValue = analogRead(sensorPin);

  // Convert to percentage
  int percentage = map(sensorValue, minValue, maxValue, 0, 100);
  percentage = constrain(percentage, 0, 100);

  // Turn everything OFF first
  digitalWrite(ledRed, LOW);
  digitalWrite(ledYellow, LOW);
  digitalWrite(ledGreen, LOW);
  digitalWrite(buzzer, LOW);

  String waterLevel;

  if (percentage < 20) {
    waterLevel = "LOW";
    digitalWrite(ledGreen, HIGH);
  }
  else if (percentage < 45) {
    waterLevel = "MEDIUM";
    digitalWrite(ledYellow, HIGH);
  }
  else if (percentage < 68) {
    waterLevel = "ALMOST FULL";

    unsigned long currentMillis = millis();
  
    if (currentMillis - previousMillis >= blinkInterval) {
      previousMillis = currentMillis;
  
      blinkState = !blinkState;  // toggle state
  
      digitalWrite(ledRed, blinkState);
      digitalWrite(buzzer, blinkState);
    }
  }
  else {
    waterLevel = "HIGH";
    digitalWrite(ledRed, HIGH);
    digitalWrite(buzzer, HIGH);
  }

  Serial.print(percentage);
  Serial.print(",");
  Serial.println(waterLevel);


  delay(2000);
}

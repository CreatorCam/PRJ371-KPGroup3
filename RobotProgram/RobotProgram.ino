// Servos
Servo base, shoulder, elbow, wrist, rotator, gripper;

// Pins
int basePin = 16;
int shoulderPin = 17;
int elbowPin = 18;
int wristPin = 19;
int rotatorPin = 20;
int gripperPin = 21;

bool stopFlag = false;

// Setup
void setup() {
  Serial.begin(115200);

  base.attach(basePin);
  shoulder.attach(shoulderPin);
  elbow.attach(elbowPin);
  wrist.attach(wristPin);
  rotator.attach(rotatorPin);
  gripper.attach(gripperPin);

  home();
}

// Loop
void loop() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd == "STOP") stopFlag = true;
    else stopFlag = false;

    if (cmd == "PICKUP") pickup();
    else if (cmd == "BLUE") placeBin1();
    else if (cmd == "RED") placeBin2();
    else if (cmd == "WHITE") placeBin3();
    else if (cmd == "HOME") home();
  }
}

// === Sequences ===
void home() {
  moveSmooth(base, 0);
  moveSmooth(shoulder, 100);   
  moveSmooth(elbow, 0);      
  moveSmooth(wrist, 90);      
  moveSmooth(rotator, 120);    
  moveSmooth(gripper, 0);      
}

void pickup() {
  moveSmooth(base, 0);         
  moveSmooth(shoulder, 20);    
  moveSmooth(elbow, 130);      
  moveSmooth(wrist, 30);       
  moveSmooth(rotator, 120);    
  moveSmooth(gripper, 160);    
  delay(500);
}

void placeBin1() { // BLUE
  moveSmooth(base, 60);

  moveSmooth(gripper, 0);   
  delay(800);               
  home();
}

void placeBin2() { // RED
  moveSmooth(base, 120);
  moveSmooth(gripper, 0);
  delay(800);
  home();
}

void placeBin3() { // WHITE
  moveSmooth(base, 180);
  moveSmooth(gripper, 0);
  delay(800);
  home();
}


// Smooth motion with STOP check
void moveSmooth(Servo &servo, int target) {
  int pos = servo.read();
  while (pos != target && !stopFlag) {
    if (pos < target) pos++;
    else pos--;
    servo.write(pos);
    delay(15); // smoothness speed
  }
}


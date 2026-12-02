#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include <PS2X_lib.h>

#define PS2_DAT 12
#define PS2_CMD 7
#define PS2_SEL 10
#define PS2_CLK 13

#define RDIR 2
#define RPWM 6
#define LDIR 4
#define LPWM 5

const int IN3 = 8;
const int IN4 = A0;
const int ENB = 3;

#define SERVO1 12
#define SERVO2 13
#define SERVO3 14

#define STOP_PULSE 307
#define RIGHT_SLOW 345
#define LEFT_SLOW 285

int servo3State = 0;

int lastState0 = -1;
int lastState1 = -1;
int lastState2 = -1;
int lastState3 = -1;
int lastStateMacro = -1;
int currentLeftSpeed = 0;
int currentRightSpeed = 0;
const int STEP_SIZE = 15;

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver(0x40);
PS2X ps2x;
int error = 0;

void update_motor_hardware(int leftSpeed, int rightSpeed);
void speed_run_smooth(int targetLeft, int targetRight);
void stopServo(int ch);
void stopAll();
void servoLeft(int ch);
void servoRight(int ch);

void setup() {
  Serial.begin(9600);

  pinMode(LDIR, OUTPUT);
  pinMode(RDIR, OUTPUT);
  pinMode(LPWM, OUTPUT);
  pinMode(RPWM, OUTPUT);

  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);
  pinMode(ENB, OUTPUT);
  digitalWrite(IN3, LOW);
  digitalWrite(IN4, LOW);
  analogWrite(ENB, 0);

  pwm.begin();
  pwm.setPWMFreq(50);
  stopAll();

  error = ps2x.config_gamepad(PS2_CLK, PS2_CMD, PS2_SEL, PS2_DAT, true, true);

  if (error == 0)
    Serial.println("PS2 OK - KHOI DONG THANH CONG");
  else
    Serial.println("PS2 ERROR - LOI PHAN CUNG TAY CAM");
}

void loop() {
  if (error != 0) return;

  if (!ps2x.read_gamepad(false, 0)) {
    Serial.println("[⚠️ CRITICAL]: MAT TIN HIEU TAY CAM!");
    speed_run_smooth(0, 0);
    delay(50);
    return;
  }
  if (ps2x.Button(PSB_TRIANGLE)) {
    digitalWrite(IN3, HIGH);
    digitalWrite(IN4, LOW);
    analogWrite(ENB, 255);
  } else if (ps2x.Button(PSB_CROSS)) {
    digitalWrite(IN3, LOW);
    digitalWrite(IN4, HIGH);
    analogWrite(ENB, 255);
  } else {
    digitalWrite(IN3, LOW);
    digitalWrite(IN4, LOW);
    analogWrite(ENB, 0);
  }

  if (ps2x.Button(PSB_PAD_UP)) {
    Serial.println("-> [DI CHUYEN]: TIEN");
    speed_run_smooth(150, 150);
  } else if (ps2x.Button(PSB_PAD_DOWN)) {
    Serial.println("-> [DI CHUYEN]: LUI");
    speed_run_smooth(-150, -150);
  } else if (ps2x.Button(PSB_PAD_LEFT)) {
    Serial.println("-> [DI CHUYEN]: QUA TRAI");
    speed_run_smooth(-200, 200);
  } else if (ps2x.Button(PSB_PAD_RIGHT)) {
    Serial.println("-> [DI CHUYEN]: QUA PHAI");
    speed_run_smooth(200, -200);
  } else {
    speed_run_smooth(0, 0);
  }

  int RX = ps2x.Analog(PSS_RX);
  int servo1Pulse = STOP_PULSE;

  if (RX < 112) {
    servo1Pulse = map(RX, 112, 0, STOP_PULSE, LEFT_SLOW);

    if (lastState1 != 1) {
      Serial.println("[SERVO LOG]: Servo 1 -> QUAY TRAI THEO ANALOG");
      lastState1 = 1;
    }
  } else if (RX > 142) {
    servo1Pulse = map(RX, 142, 255, STOP_PULSE, RIGHT_SLOW);

    if (lastState1 != 2) {
      Serial.println("[SERVO LOG]: Servo 1 -> QUAY PHAI THEO ANALOG");
      lastState1 = 2;
    }
  } else {
    servo1Pulse = STOP_PULSE;

    if (lastState1 != 0) {
      Serial.println("[SERVO LOG]: Servo 1 -> [DA DUNG]");
      lastState1 = 0;
    }
  }

  pwm.setPWM(SERVO1, 0, servo1Pulse);
  if (ps2x.Button(PSB_SQUARE)) {
    if (lastState2 != 1) {
      servoLeft(SERVO2);
      lastState2 = 1;
      Serial.println("[SERVO LOG]: Servo 2 -> QUAY TRAI");
    }
  } else if (ps2x.Button(PSB_CIRCLE)) {
    if (lastState2 != 2) {
      servoRight(SERVO2);
      lastState2 = 2;
      Serial.println("[SERVO LOG]: Servo 2 -> QUAY PHAI");
    }
  } else {
    if (lastState2 != 0) {
      stopServo(SERVO2);
      lastState2 = 0;
      Serial.println("[SERVO LOG]: Servo 2 -> [DA DUNG]");
    }
  }

  if (ps2x.ButtonPressed(PSB_R2)) {
    servo3State = 1;
    Serial.println("[SERVO LOG]: Servo 3 -> KICH HOAT TRANG THAI KHIEU TRAI");
  }
  if (ps2x.Button(PSB_L2)) {
    servo3State = 0;
    if (lastState3 != 2) {
      servoRight(SERVO3);
      lastState3 = 2;
      Serial.println("[SERVO LOG]: Servo 3 -> NHA CHU KY (QUAY PHAI)");
    }
  } else {
    if (servo3State == 1) {
      if (lastState3 != 1) {
        servoLeft(SERVO3);
        lastState3 = 1;
        Serial.println("[SERVO LOG]: Servo 3 -> GIU TRANG THAI (QUAY TRAI)");
      }
    } else {
      if (lastState3 != 0) {
        stopServo(SERVO3);
        lastState3 = 0;
        Serial.println("[SERVO LOG]: Servo 3 -> [DA DUNG]");
      }
    }
  }

  delay(35);
}

void speed_run_smooth(int targetLeft, int targetRight) {

  if (currentLeftSpeed < targetLeft) {
    currentLeftSpeed += STEP_SIZE;
    if (currentLeftSpeed > targetLeft) currentLeftSpeed = targetLeft; 
  } else if (currentLeftSpeed > targetLeft) {
    currentLeftSpeed -= STEP_SIZE;
    if (currentLeftSpeed < targetLeft) currentLeftSpeed = targetLeft; 
  }

  if (currentRightSpeed < targetRight) {
    currentRightSpeed += STEP_SIZE;
    if (currentRightSpeed > targetRight) currentRightSpeed = targetRight;
  } else if (currentRightSpeed > targetRight) {
    currentRightSpeed -= STEP_SIZE;
    if (currentRightSpeed < targetRight) currentRightSpeed = targetRight;
  }

  update_motor_hardware(currentLeftSpeed, currentRightSpeed);
}

void update_motor_hardware(int leftSpeed, int rightSpeed) {
  if (leftSpeed < 0) {
    analogWrite(LPWM, 255 + leftSpeed);
    digitalWrite(LDIR, HIGH);
  } else {
    analogWrite(LPWM, leftSpeed);
    digitalWrite(LDIR, LOW);
  }

  if (rightSpeed < 0) {
    analogWrite(RPWM, 255 + rightSpeed);
    digitalWrite(RDIR, HIGH);
  } else {
    analogWrite(RPWM, rightSpeed);
    digitalWrite(RDIR, LOW);
  }
}

void servoLeft(int ch) {
  pwm.setPWM(ch, 0, LEFT_SLOW);
}
void servoRight(int ch) {
  pwm.setPWM(ch, 0, RIGHT_SLOW);
}
void stopServo(int ch) {
  pwm.setPWM(ch, 0, STOP_PULSE);
}
void stopAll() {
  stopServo(SERVO1);
  stopServo(SERVO2);
  stopServo(SERVO3);
}
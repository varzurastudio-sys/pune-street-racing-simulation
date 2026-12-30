#include "PSDVehiclePawn.h"
#include "PSDMapSubsystem.h"
#include "PSDGameMode.h"
#include "Camera/CameraComponent.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/InputComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/SpringArmComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

static const FName WheelBones[4] = { TEXT("Wheel_FL"), TEXT("Wheel_FR"), TEXT("Wheel_RL"), TEXT("Wheel_RR") };
static const FVector WheelPos[4] = { { 125.05, -75.25, 31.5 }, { 125.05, 75.25, 31.5 }, { -125.05, -75.25, 31.5 }, { -125.05, 75.25, 31.5 } };

static void CommonWheel(UChaosVehicleWheel& W)
{
	W.WheelRadius = 31.5f; W.WheelWidth = 19.5f; W.FrictionForceMultiplier = 2.6f; W.CorneringStiffness = 850.f; W.bABSEnabled = true; W.bTractionControlEnabled = false;
	W.SuspensionMaxRaise = 8.f; W.SuspensionMaxDrop = 11.f; W.SuspensionDampingRatio = 0.42f; W.WheelLoadRatio = 0.5f;
}
UPSDWheelFront::UPSDWheelFront() { CommonWheel(*this); AxleType = EAxleType::Front; bAffectedBySteering = true; bAffectedByEngine = true; bAffectedByBrake = true; bAffectedByHandbrake = false; MaxSteerAngle = 32.f; SpringRate = 245.f; SpringPreload = 50.f; RollbarScaling = 0.2f; MaxBrakeTorque = 1050.f; }
UPSDWheelRear::UPSDWheelRear() { CommonWheel(*this); AxleType = EAxleType::Rear; bAffectedBySteering = false; bAffectedByEngine = false; bAffectedByBrake = true; bAffectedByHandbrake = true; SpringRate = 210.f; SpringPreload = 50.f; RollbarScaling = 0.12f; MaxBrakeTorque = 600.f; MaxHandBrakeTorque = 1500.f; }

APSDVehiclePawn::APSDVehiclePawn()
{
	PrimaryActorTick.bCanEverTick = true;
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> Body(TEXT("/Game/Vehicles/SK_Altroz.SK_Altroz"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Wheel(TEXT("/Game/Vehicles/SM_Wheel.SM_Wheel"));
	if (Body.Succeeded()) GetMesh()->SetSkeletalMesh(Body.Object);
	GetMesh()->SetSimulatePhysics(true); GetMesh()->SetCollisionProfileName(TEXT("Vehicle"));

	Vehicle = CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent());
	Vehicle->Mass = 1111.f; Vehicle->ChassisWidth = 175.5f; Vehicle->ChassisHeight = 152.3f; Vehicle->DragCoefficient = 0.32f; Vehicle->DownforceCoefficient = 0.05f;
	Vehicle->bEnableCenterOfMassOverride = true; Vehicle->CenterOfMassOverride = FVector(25.f, 0.f, 54.f);
	Vehicle->WheelSetups.SetNum(4);
	for (int32 I = 0; I < 4; ++I) { Vehicle->WheelSetups[I].WheelClass = I < 2 ? UPSDWheelFront::StaticClass() : UPSDWheelRear::StaticClass(); Vehicle->WheelSetups[I].BoneName = WheelBones[I]; Vehicle->WheelSetups[I].AdditionalOffset = FVector::ZeroVector; }

	FVehicleEngineConfig& E = Vehicle->EngineSetup; E.MaxTorque = 115.f; E.MaxRPM = 6500.f; E.EngineIdleRPM = 850.f; E.EngineBrakeEffect = 0.12f; E.EngineRevUpMOI = 3.f; E.EngineRevDownRate = 1400.f;
	FRichCurve* T = E.TorqueCurve.GetRichCurve(); T->Reset(); const float Curve[][2] = { { 700, 62 }, { 1200, 84 }, { 1800, 100 }, { 2500, 111 }, { 3250, 115 }, { 4500, 112 }, { 5500, 107 }, { 6000, 103 }, { 6500, 86 } };
	for (const auto& K : Curve) T->AddKey(K[0], K[1] / 115.f);
	Vehicle->DifferentialSetup.DifferentialType = EVehicleDifferential::FrontWheelDrive;
	FVehicleTransmissionConfig& G = Vehicle->TransmissionSetup; G.bUseAutomaticGears = true; G.bUseAutoReverse = true; G.FinalRatio = 4.35f; G.ForwardGearRatios = { 3.55f, 1.95f, 1.28f, 0.95f, 0.76f }; G.ReverseGearRatios = { 3.42f }; G.ChangeUpRPM = 5600.f; G.ChangeDownRPM = 2000.f; G.GearChangeTime = 0.28f; G.TransmissionEfficiency = 0.88f;
	Vehicle->SteeringSetup.SteeringType = ESteeringType::Ackermann; Vehicle->SteeringSetup.AngleRatio = 0.75f;
	FRichCurve* S = Vehicle->SteeringSetup.SteeringCurve.GetRichCurve(); S->Reset(); const float Steering[][2] = { { 0, 1.f }, { 30, .78f }, { 60, .42f }, { 90, .27f }, { 140, .19f } }; for (const auto& K : Steering) S->AddKey(K[0], K[1]);

	for (int32 I = 0; I < 4; ++I) { UStaticMeshComponent* W = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("VisualWheel%d"), I)); W->SetupAttachment(GetMesh()); W->SetCollisionEnabled(ECollisionEnabled::NoCollision); W->SetRelativeLocation(WheelPos[I]); if (Wheel.Succeeded()) W->SetStaticMesh(Wheel.Object); WheelMesh.Add(W); }
	Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("Arm")); Arm->SetupAttachment(GetMesh()); Arm->TargetArmLength = 570.f; Arm->SetRelativeLocation(FVector(0, 0, 100)); Arm->SocketOffset = FVector(0, 0, 80); Arm->bInheritPitch = false; Arm->bInheritRoll = false; Arm->bEnableCameraRotationLag = true; Arm->CameraRotationLagSpeed = 5.f; Arm->ProbeSize = 15.f;
	Cam = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera")); Cam->SetupAttachment(Arm);
	auto Lamp = [this](const TCHAR* N, float Y) { USpotLightComponent* L = CreateDefaultSubobject<USpotLightComponent>(N); L->SetupAttachment(GetMesh()); L->SetRelativeLocationAndRotation(FVector(195, Y, 72), FRotator(-3, 0, 0)); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(9000.f); L->SetOuterConeAngle(32.f); L->SetInnerConeAngle(12.f); L->SetAttenuationRadius(8000.f); L->SetLightColor(FLinearColor(1.f, .94f, .84f)); L->SetVisibility(false); return L; };
	HeadL = Lamp(TEXT("HeadL"), -58.f); HeadR = Lamp(TEXT("HeadR"), 58.f);
}

void APSDVehiclePawn::BeginPlay()
{
	Super::BeginPlay();
	for (const FName& B : WheelBones) GetMesh()->HideBoneByName(B, EPhysBodyOp::PBO_None);     // the static wheels below are animated in code, so no Animation Blueprint is needed
	for (int32 I = 0; I < GetMesh()->GetNumMaterials(); ++I) if (UMaterialInstanceDynamic* M = GetMesh()->CreateDynamicMaterialInstance(I)) Mids.Add(M);
}

void APSDVehiclePawn::SetupPlayerInputComponent(UInputComponent* In)
{
	Super::SetupPlayerInputComponent(In);
	In->BindAxis("Throttle", this, &APSDVehiclePawn::Throttle); In->BindAxis("Brake", this, &APSDVehiclePawn::Brake); In->BindAxis("Steer", this, &APSDVehiclePawn::Steer);
	In->BindAction("Handbrake", IE_Pressed, this, &APSDVehiclePawn::HandbrakeOn); In->BindAction("Handbrake", IE_Released, this, &APSDVehiclePawn::HandbrakeOff);
	In->BindAction("Camera", IE_Pressed, this, &APSDVehiclePawn::NextCamera); In->BindAction("Lights", IE_Pressed, this, &APSDVehiclePawn::ToggleLights); In->BindAction("IndicateLeft", IE_Pressed, this, &APSDVehiclePawn::IndicateLeft); In->BindAction("IndicateRight", IE_Pressed, this, &APSDVehiclePawn::IndicateRight);
	In->BindAction("ShiftUp", IE_Pressed, this, &APSDVehiclePawn::ShiftUp); In->BindAction("ShiftDown", IE_Pressed, this, &APSDVehiclePawn::ShiftDown); In->BindAction("Recover", IE_Pressed, this, &APSDVehiclePawn::Recover);
}
void APSDVehiclePawn::Throttle(float V) { ThrottleIn = bLocked ? 0.f : FMath::Max(0.f, V); Vehicle->SetThrottleInput(ThrottleIn); }
void APSDVehiclePawn::Brake(float V) { BrakeIn = FMath::Max(0.f, V); Vehicle->SetBrakeInput(BrakeIn); }
void APSDVehiclePawn::Steer(float V) { Vehicle->SetSteeringInput(V); }
void APSDVehiclePawn::HandbrakeOn() { Vehicle->SetHandbrakeInput(true); }
void APSDVehiclePawn::HandbrakeOff() { Vehicle->SetHandbrakeInput(bLocked); }
void APSDVehiclePawn::ToggleLights() { bHeadlights = !bHeadlights; }
void APSDVehiclePawn::IndicateLeft() { Indicator = Indicator == 1 ? 0 : 1; }
void APSDVehiclePawn::IndicateRight() { Indicator = Indicator == 2 ? 0 : 2; }
void APSDVehiclePawn::ShiftUp() { Vehicle->SetUseAutomaticGears(false); Vehicle->SetTargetGear(Vehicle->GetCurrentGear() + 1, false); }
void APSDVehiclePawn::ShiftDown() { Vehicle->SetUseAutomaticGears(false); Vehicle->SetTargetGear(Vehicle->GetCurrentGear() - 1, false); }
void APSDVehiclePawn::NextCamera() { Camera = EPSDCamera((uint8(Camera) + 1) % uint8(EPSDCamera::Count)); }
void APSDVehiclePawn::SetDriverInput(float T, float B, float S, bool H) { Throttle(T); Brake(B); Steer(S); Vehicle->SetHandbrakeInput(H || bLocked); }
void APSDVehiclePawn::SetLocked(bool L) { bLocked = L; Vehicle->SetHandbrakeInput(L); if (L) Vehicle->SetThrottleInput(0.f); }
void APSDVehiclePawn::SetWet(bool W) { for (int32 I = 0; I < Vehicle->Wheels.Num(); ++I) Vehicle->SetWheelFrictionMultiplier(I, W ? 1.92f : 2.6f); }
void APSDVehiclePawn::SetPaint(const FLinearColor& C) { for (UMaterialInstanceDynamic* M : Mids) M->SetVectorParameterValue(TEXT("Paint"), C); }
float APSDVehiclePawn::SpeedKmh() const { return FMath::Abs(Vehicle->GetForwardSpeed()) * 0.036f; }
float APSDVehiclePawn::Rpm() const { return Vehicle->GetEngineRotationSpeed(); }
int32 APSDVehiclePawn::Gear() const { return Vehicle->GetCurrentGear(); }
void APSDVehiclePawn::ResetTo(const FTransform& T) { SetActorTransform(T, false, nullptr, ETeleportType::ResetPhysics); GetMesh()->SetPhysicsLinearVelocity(FVector::ZeroVector); GetMesh()->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector); Vehicle->SetUseAutomaticGears(true); }
void APSDVehiclePawn::Recover()
{
	const UPSDMapSubsystem* Map = GetGameInstance()->GetSubsystem<UPSDMapSubsystem>(); float D, S; if (!Map) return;
	if (const FPSDEdge* E = Map->NearestEdge(GetActorLocation(), D, S)) { FVector Dir; const FVector P = E->At(S, Dir); if (!E->bOneWay && FVector::DotProduct(Dir, GetActorForwardVector()) < 0) Dir = -Dir; ResetTo(FTransform(Dir.Rotation(), P + FVector(Dir.Y, -Dir.X, 0) * (E->bOneWay ? 0.f : E->HalfWidth * .4f) + FVector(0, 0, 30))); }
}

void APSDVehiclePawn::Tick(float Dt) { Super::Tick(Dt); UpdateWheels(); UpdateLamps(); if (IsPlayerControlled()) UpdateCamera(Dt); }
void APSDVehiclePawn::UpdateWheels()
{
	for (int32 I = 0; I < WheelMesh.Num() && I < Vehicle->Wheels.Num(); ++I)
	{
		const UChaosVehicleWheel* W = Vehicle->Wheels[I]; if (!W) continue; const bool bRight = I % 2 == 1;
		WheelMesh[I]->SetRelativeLocation(WheelPos[I] + FVector(0, 0, W->GetSuspensionOffset()));
		const FQuat Yaw(FVector::UpVector, FMath::DegreesToRadians(W->GetSteerAngle() + (bRight ? 180.f : 0.f))), Spin(FVector::RightVector, FMath::DegreesToRadians(bRight ? W->GetRotationAngle() : -W->GetRotationAngle()));
		WheelMesh[I]->SetRelativeRotation(Yaw * Spin);
	}
}
void APSDVehiclePawn::UpdateLamps()
{
	const bool Blink = FMath::Fmod(GetWorld()->GetTimeSeconds(), 0.7) < 0.35; HeadL->SetVisibility(bHeadlights); HeadR->SetVisibility(bHeadlights);
	for (UMaterialInstanceDynamic* M : Mids) { M->SetScalarParameterValue(TEXT("Brake"), BrakeIn > .03f ? 1.f : 0.f); M->SetScalarParameterValue(TEXT("Head"), bHeadlights ? 1.f : 0.f); M->SetScalarParameterValue(TEXT("IndL"), Indicator == 1 && Blink ? 1.f : 0.f); M->SetScalarParameterValue(TEXT("IndR"), Indicator == 2 && Blink ? 1.f : 0.f); }
}
void APSDVehiclePawn::UpdateCamera(float Dt)
{
	const float V = SpeedKmh() / 3.6f; const bool Fixed = Camera == EPSDCamera::Cockpit || Camera == EPSDCamera::Bonnet; USceneComponent* Want = Fixed ? static_cast<USceneComponent*>(GetMesh()) : Arm;
	if (Cam->GetAttachParent() != Want) Cam->AttachToComponent(Want, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Fixed ? NAME_None : USpringArmComponent::SocketName);
	ShakeT += Dt * (8.f + V * .6f); const float A = ShakeScale * FMath::Square(FMath::Min(1.f, V / 45.f)) * 1.2f; const FVector Shake(0, FMath::Sin(ShakeT * 2.3f) * A, FMath::Sin(ShakeT * 3.1f + 1.f) * A);
	float F = BaseFOV;
	switch (Camera)
	{
	case EPSDCamera::Chase: Arm->TargetArmLength = 570.f; Arm->SocketOffset = FVector(0, 0, 80); Cam->SetRelativeLocationAndRotation(Shake, FRotator(-7, 0, 0)); F += FMath::Min(12.f, V * .26f); break;
	case EPSDCamera::LowRear: Arm->TargetArmLength = 490.f; Arm->SocketOffset = FVector(0, 0, -38); Cam->SetRelativeLocationAndRotation(Shake, FRotator(3, 0, 0)); F += FMath::Min(10.f, V * .26f) - 6.f; break;
	case EPSDCamera::Cockpit: Cam->SetRelativeLocationAndRotation(FVector(-30, 36, 118) + Shake * .35f, FRotator(-2, Vehicle->GetSteeringInput() * 12.f, 0)); F += 6.f; break;   // right-hand drive
	case EPSDCamera::Bonnet: Cam->SetRelativeLocationAndRotation(FVector(95, 0, 116) + Shake, FRotator(-1.5f, 0, 0)); F += 6.f; break;
	default: break;
	}
	Cam->SetFieldOfView(FMath::FInterpTo(Cam->FieldOfView, F, Dt, 5.f));
}

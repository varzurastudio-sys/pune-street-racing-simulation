#pragma once
#include "CoreMinimal.h"
#include "WheeledVehiclePawn.h"
#include "ChaosVehicleWheel.h"
#include "PSDVehiclePawn.generated.h"
class UCameraComponent; class USpringArmComponent; class USpotLightComponent; class UStaticMeshComponent; class UChaosWheeledVehicleMovementComponent;

UCLASS() class UPSDWheelFront : public UChaosVehicleWheel { GENERATED_BODY() public: UPSDWheelFront(); };
UCLASS() class UPSDWheelRear : public UChaosVehicleWheel { GENERATED_BODY() public: UPSDWheelRear(); };

UENUM() enum class EPSDCamera : uint8 { Chase, LowRear, Cockpit, Bonnet, Count };

/** Front-wheel-drive hatchback on Chaos Vehicles. Numbers match web/js/physics.js SPEC. */
UCLASS()
class PUNESTREETDRIVE_API APSDVehiclePawn : public AWheeledVehiclePawn
{
	GENERATED_BODY()
public:
	APSDVehiclePawn();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* Input) override;

	void SetDriverInput(float Throttle, float Brake, float Steer, bool bHandbrake);
	void SetPaint(const FLinearColor& Colour);
	void SetLocked(bool bInLocked);                 // held on the grid / during ignition
	void SetWet(bool bWet);
	void ResetTo(const FTransform& T);
	float SpeedKmh() const; float Rpm() const; int32 Gear() const;
	UChaosWheeledVehicleMovementComponent* Move() const { return Vehicle; }
	EPSDCamera Camera = EPSDCamera::Chase;
	bool bHeadlights = false; int32 Indicator = 0;  // 0 off, 1 left, 2 right
	UPROPERTY(EditAnywhere, Category = "Camera", meta = (ClampMin = 45, ClampMax = 100)) float BaseFOV = 70.f;
	UPROPERTY(EditAnywhere, Category = "Camera") float ShakeScale = 1.f;
private:
	void Throttle(float V); void Brake(float V); void Steer(float V);
	void HandbrakeOn(); void HandbrakeOff(); void NextCamera(); void ToggleLights(); void IndicateLeft(); void IndicateRight(); void ShiftUp(); void ShiftDown(); void Recover();
	void UpdateCamera(float Dt); void UpdateWheels(); void UpdateLamps();
	UPROPERTY() TObjectPtr<UChaosWheeledVehicleMovementComponent> Vehicle;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Cam;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpotLightComponent> HeadL;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpotLightComponent> HeadR;
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UStaticMeshComponent>> WheelMesh;
	UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> Mids;
	float BrakeIn = 0, ThrottleIn = 0, ShakeT = 0; bool bLocked = false;
};

#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "PSDAIDriver.generated.h"
/** Follows the circuit's speed profile with the same vehicle physics as the player. */
UCLASS()
class UPSDAIDriver : public UActorComponent
{
	GENERATED_BODY()
public:
	UPSDAIDriver() { PrimaryComponentTick.bCanEverTick = true; }
	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn) override;
	float Skill = 1.f, Offset = 0.f; bool bActive = false;
private:
	int32 Index = INDEX_NONE; float CurOffset = 0.f, Stuck = 0.f;
};

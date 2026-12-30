#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PSDWeather.generated.h"
UENUM(BlueprintType) enum class EPSDWeather : uint8 { ClearAfternoon, GoldenHour, Night, Monsoon };
/** Sun, sky, fog and post settings for the four presets. Road materials read "Wetness" from MPC_Weather. */
UCLASS()
class APSDWeather : public AActor
{
	GENERATED_BODY()
public:
	APSDWeather(); virtual void BeginPlay() override; void Apply(EPSDWeather P); EPSDWeather Preset = EPSDWeather::ClearAfternoon;
private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UDirectionalLightComponent> Sun; UPROPERTY(VisibleAnywhere) TObjectPtr<class USkyLightComponent> Sky; UPROPERTY(VisibleAnywhere) TObjectPtr<class USkyAtmosphereComponent> Atmosphere; UPROPERTY(VisibleAnywhere) TObjectPtr<class UVolumetricCloudComponent> Clouds; UPROPERTY(VisibleAnywhere) TObjectPtr<class UExponentialHeightFogComponent> Fog; UPROPERTY(VisibleAnywhere) TObjectPtr<class UPostProcessComponent> Post; UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> Lamps;
};

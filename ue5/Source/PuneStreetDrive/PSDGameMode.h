#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "PSDGameMode.generated.h"
class APSDVehiclePawn; class APSDTraffic; class APSDWeather; class UPSDMapSubsystem;
UENUM(BlueprintType) enum class EPSDMode : uint8 { FreeDrive, TimeTrial, Race };
UENUM(BlueprintType) enum class EPSDState : uint8 { Menu, Ignition, Countdown, Driving, Finished };

/** Owns mode flow, laps, checkpoints and race order. Civilian traffic exists only in FreeDrive. */
UCLASS()
class PUNESTREETDRIVE_API APSDGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	APSDGameMode();
	virtual void StartPlay() override; virtual void Tick(float Dt) override;
	UFUNCTION(Exec) void PSDStart(int32 Mode);          // console: PSDStart 0|1|2
	UFUNCTION(Exec) void PSDWeather(int32 Preset);      // console: PSDWeather 0..3
	void MenuUp(); void MenuDown(); void Confirm(); void CycleWeather(); void ToMenu();

	struct FEntry { TWeakObjectPtr<APSDVehiclePawn> Car; FString Name; int32 Index = 0, Total = 0; float Finish = 0; };
	TArray<FEntry> Entries;                               // [0] is the player
	EPSDState State = EPSDState::Menu; EPSDMode Mode = EPSDMode::FreeDrive; int32 MenuItem = 0, Laps = 2, Lap = 0, Checkpoint = 0; float Clock = 0, LapTime = 0, Best = 0, Last = 0, Phase = 0; FString Message; float MessageTime = 0;
	static constexpr int32 NumCheckpoints = 8;
	int32 CheckpointIndex() const; int32 PlayerPosition() const; void Say(const FString& S, float Secs = 3.f) { Message = S; MessageTime = Secs; }
private:
	void Progress(FEntry& E); void ClearRivals(); void SetRaceBarriers(bool bOn);
	UPROPERTY() TObjectPtr<APSDTraffic> Traffic; UPROPERTY() TObjectPtr<APSDWeather> Weather; UPROPERTY() TObjectPtr<UPSDMapSubsystem> Map;
	UPROPERTY() TArray<TObjectPtr<APSDVehiclePawn>> Rivals;
};

#include "PSDGameMode.h"
#include "PSDAIDriver.h"
#include "PSDHUD.h"
#include "PSDMapSubsystem.h"
#include "PSDTraffic.h"
#include "PSDVehiclePawn.h"
#include "PSDWeather.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

APSDGameMode::APSDGameMode() { PrimaryActorTick.bCanEverTick = true; DefaultPawnClass = nullptr; HUDClass = APSDHUD::StaticClass(); }

void APSDGameMode::StartPlay()
{
	Super::StartPlay(); Map = GetGameInstance()->GetSubsystem<UPSDMapSubsystem>();
	FActorSpawnParameters SP; SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	for (TActorIterator<APSDWeather> It(GetWorld()); It; ++It) Weather = *It; if (!Weather) Weather = GetWorld()->SpawnActor<APSDWeather>(SP);
	Traffic = GetWorld()->SpawnActor<APSDTraffic>(SP);
	APSDVehiclePawn* Car = GetWorld()->SpawnActor<APSDVehiclePawn>(APSDVehiclePawn::StaticClass(), Map->FreeDriveStart(), SP);
	Entries.Add({ Car, TEXT("You") }); APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC->Possess(Car); Car->SetLocked(true);
	if (UInputComponent* In = PC->InputComponent) { In->BindAction("MenuUp", IE_Pressed, this, &APSDGameMode::MenuUp); In->BindAction("MenuDown", IE_Pressed, this, &APSDGameMode::MenuDown); In->BindAction("Confirm", IE_Pressed, this, &APSDGameMode::Confirm); In->BindAction("Weather", IE_Pressed, this, &APSDGameMode::CycleWeather); In->BindAction("Menu", IE_Pressed, this, &APSDGameMode::ToMenu); }
	SetRaceBarriers(false);
}
void APSDGameMode::MenuUp() { if (State == EPSDState::Menu) MenuItem = (MenuItem + 2) % 3; }
void APSDGameMode::MenuDown() { if (State == EPSDState::Menu) MenuItem = (MenuItem + 1) % 3; }
void APSDGameMode::Confirm() { if (State == EPSDState::Menu) PSDStart(MenuItem); else if (State == EPSDState::Finished) PSDStart(int32(Mode)); }
void APSDGameMode::CycleWeather() { PSDWeather((int32(Weather->Preset) + 1) % 4); }
void APSDGameMode::PSDWeather(int32 P) { Weather->Apply(EPSDWeather(FMath::Clamp(P, 0, 3))); for (FEntry& E : Entries) if (E.Car.IsValid()) { E.Car->SetWet(Weather->Preset == EPSDWeather::Monsoon); E.Car->bHeadlights = Weather->Preset != EPSDWeather::ClearAfternoon; } }
void APSDGameMode::ClearRivals() { for (APSDVehiclePawn* R : Rivals) if (R) R->Destroy(); Rivals.Reset(); Entries.SetNum(1); }
void APSDGameMode::ToMenu() { ClearRivals(); Traffic->SetActive(false); SetRaceBarriers(false); State = EPSDState::Menu; Entries[0].Car->ResetTo(Map->FreeDriveStart()); Entries[0].Car->SetLocked(true); }
void APSDGameMode::SetRaceBarriers(bool On) { TArray<AActor*> A; UGameplayStatics::GetAllActorsWithTag(this, TEXT("RaceOnly"), A); for (AActor* B : A) { B->SetActorHiddenInGame(!On); B->SetActorEnableCollision(On); } }

void APSDGameMode::PSDStart(int32 InMode)
{
	Mode = EPSDMode(FMath::Clamp(InMode, 0, 2)); ClearRivals(); const bool Closed = Mode != EPSDMode::FreeDrive; SetRaceBarriers(Closed); Traffic->SetActive(!Closed);
	APSDVehiclePawn* Me = Entries[0].Car.Get(); Me->ResetTo(Mode == EPSDMode::FreeDrive ? Map->FreeDriveStart() : Map->GridSlot(Mode == EPSDMode::Race ? 5 : 0)); Me->SetLocked(true);
	if (Mode == EPSDMode::Race)
	{
		static const TCHAR* Names[] = { TEXT("Aarav"), TEXT("Ishita"), TEXT("Kabir"), TEXT("Meera"), TEXT("Rohan") }; static const FLinearColor Paint[] = { { .7f, .7f, .67f }, { .01f, .06f, .3f }, { .05f, .055f, .06f }, { .35f, .15f, .02f }, { .01f, .1f, .05f } };
		FActorSpawnParameters SP; SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		for (int32 I = 0; I < 5; ++I) { APSDVehiclePawn* R = GetWorld()->SpawnActor<APSDVehiclePawn>(APSDVehiclePawn::StaticClass(), Map->GridSlot(I), SP); R->SetPaint(Paint[I]); UPSDAIDriver* D = NewObject<UPSDAIDriver>(R); D->Skill = .985f - I * .022f; D->Offset = I % 2 ? 120.f : -120.f; D->RegisterComponent(); Rivals.Add(R); Entries.Add({ R, Names[I] }); }
	}
	for (FEntry& E : Entries) { E.Finish = 0; E.Index = Map->NearestCircuit(E.Car->GetActorLocation()); E.Total = E.Index > Map->Circuit.Num() / 2 ? E.Index - Map->Circuit.Num() : E.Index; }
	Lap = Checkpoint = 0; Clock = LapTime = Last = Phase = 0; State = EPSDState::Ignition; PSDWeather(int32(Weather->Preset));
}

int32 APSDGameMode::CheckpointIndex() const { const int32 N = Map ? Map->Circuit.Num() : 1; return FMath::RoundToInt(N * float((Checkpoint + 1) % NumCheckpoints) / NumCheckpoints) % N; }
int32 APSDGameMode::PlayerPosition() const { int32 P = 1; auto Score = [](const FEntry& E) { return E.Finish > 0 ? 1e6f - E.Finish : float(E.Total); }; for (int32 I = 1; I < Entries.Num(); ++I) if (Score(Entries[I]) > Score(Entries[0])) ++P; return P; }
void APSDGameMode::Progress(FEntry& E) { const int32 N = Map->Circuit.Num(), I = Map->NearestCircuit(E.Car->GetActorLocation(), E.Index); int32 D = I - E.Index; if (D > N / 2) D -= N; if (D < -N / 2) D += N; E.Index = I; E.Total += D; }

void APSDGameMode::Tick(float Dt)
{
	Super::Tick(Dt); if (!Map || Entries.IsEmpty() || !Entries[0].Car.IsValid()) return; if (MessageTime > 0 && (MessageTime -= Dt) <= 0) Message.Reset(); Phase += Dt;
	auto Release = [this] { State = EPSDState::Driving; for (FEntry& E : Entries) { E.Car->SetLocked(false); if (UPSDAIDriver* D = E.Car->FindComponentByClass<UPSDAIDriver>()) D->bActive = true; } };
	if (State == EPSDState::Ignition && Phase > 3.f) { Phase = 0; if (Mode == EPSDMode::FreeDrive) { Release(); Say(TEXT("10 Biz Park, New Airport Road. Keep left.")); } else State = EPSDState::Countdown; }
	else if (State == EPSDState::Countdown && Phase > 3.f) Release();
	if (State != EPSDState::Driving && State != EPSDState::Finished) return; Clock += Dt; if (Mode == EPSDMode::FreeDrive) return;
	const int32 N = Map->Circuit.Num(); for (FEntry& E : Entries) { Progress(E); if (E.Total >= Laps * N && E.Finish == 0 && &E != &Entries[0]) E.Finish = Clock; } if (State == EPSDState::Finished) return;
	LapTime += Dt; if (Entries[0].Total < Lap * N + FMath::RoundToInt(N * float(Checkpoint + 1) / NumCheckpoints)) return;
	if (++Checkpoint < NumCheckpoints) return; Checkpoint = 0; ++Lap; Last = LapTime; LapTime = 0; const bool PB = Best == 0 || Last < Best; if (PB) Best = Last; Say(FString::Printf(TEXT("%d:%06.3f%s"), int32(Last) / 60, FMath::Fmod(Last, 60.f), PB ? TEXT("  New best") : TEXT("")), 4.f);
	if (Mode == EPSDMode::Race && Lap >= Laps) { Entries[0].Finish = Clock; State = EPSDState::Finished; Entries[0].Car->SetLocked(true); }
}

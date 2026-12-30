#include "PSDAIDriver.h"
#include "PSDMapSubsystem.h"
#include "PSDVehiclePawn.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Engine/GameInstance.h"
#include "Kismet/GameplayStatics.h"

void UPSDAIDriver::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn)
{
	Super::TickComponent(Dt, Type, Fn);
	APSDVehiclePawn* Car = Cast<APSDVehiclePawn>(GetOwner()); const UPSDMapSubsystem* Map = GetWorld()->GetGameInstance()->GetSubsystem<UPSDMapSubsystem>();
	if (!Car || !Map || Map->Circuit.IsEmpty()) return; if (!bActive) { Car->SetDriverInput(0, 0, 0, true); return; }
	const int32 N = Map->Circuit.Num(); const FVector P = Car->GetActorLocation(), F = Car->GetActorForwardVector(), R = Car->GetActorRightVector(); const float V = FMath::Max(0.f, Car->Move()->GetForwardSpeed());
	Index = Map->NearestCircuit(P, Index); float Want = Offset, Limit = 1e6f;
	TArray<AActor*> Cars; UGameplayStatics::GetAllActorsOfClass(this, APSDVehiclePawn::StaticClass(), Cars);
	for (AActor* A : Cars) if (A != Car) { const FVector D = A->GetActorLocation() - P; const float Ahead = FVector::DotProduct(D, F), Side = FVector::DotProduct(D, R); if (Ahead > 0 && Ahead < 900 + V * .8f && FMath::Abs(Side) < 210) { Want = CurOffset + (Side > 0 ? 230.f : -230.f); if (FMath::Abs(Side) < 170) Limit = FMath::Min(Limit, FMath::Max(0.f, FVector::DotProduct(A->GetVelocity(), F)) + (Ahead - 430.f) * 1.4f); } }
	CurOffset = FMath::FInterpConstantTo(CurOffset, FMath::Clamp(Want, -300.f, 300.f), Dt, 240.f);
	const int32 T = (Index + FMath::Max(2, FMath::RoundToInt((350.f + V * .52f) / 400.f))) % N; const FVector D = Map->CircuitDir(T), Goal = Map->Circuit[T] + FVector(D.Y, -D.X, 0) * CurOffset;
	const FVector L = Car->GetActorTransform().InverseTransformPosition(FVector(Goal.X, Goal.Y, P.Z)); const float Curv = 2.f * L.Y / FMath::Max(1.f, FVector2D(L).SizeSquared()), Angle = FMath::RadiansToDegrees(FMath::Atan(Curv * (250.f + V * V * .000035f)));
	const float Lock = 32.f * FMath::Lerp(1.f, .27f, FMath::Clamp(V / 2500.f, 0.f, 1.f)), Target = FMath::Min(Limit, Map->CircuitSpeed[(Index + 1 + FMath::RoundToInt(V * .12f / 400.f)) % N] * Skill), E = (Target - V) / 100.f;
	Stuck = V < 120.f && Target > 300.f ? Stuck + Dt : FMath::Max(0.f, Stuck - Dt);
	if (Stuck > 2.5f) { Car->SetDriverInput(0.f, .7f, -FMath::Sign(Angle), false); if (Stuck > 4.5f) Stuck = 0.f; return; }     // auto-reverse backs the car off
	Car->SetDriverInput(E > 0 ? FMath::Min(1.f, E * .6f + .15f) : 0.f, E < -.6f ? FMath::Min(1.f, -E * .28f) : 0.f, FMath::Clamp(Angle / Lock, -1.f, 1.f), false);
}

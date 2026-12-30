#include "PSDTraffic.h"
#include "PSDMapSubsystem.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Kismet/GameplayStatics.h"

namespace { struct FKind { const TCHAR* Name; float Weight, Speed, HalfLen; }; const FKind Kinds[] = { { TEXT("scooter"), 26, 1100, 80 }, { TEXT("moto"), 18, 1250, 90 }, { TEXT("auto"), 16, 900, 130 }, { TEXT("kwid"), 37, 1200, 187 }, { TEXT("bus"), 3, 900, 520 } };
float Pull(const FPSDEdge& E) { return E.Class == TEXT("service") ? 0.f : E.Class == TEXT("residential") || E.Class == TEXT("living_street") ? 1.f : 8.f; } }

APSDTraffic::APSDTraffic() { PrimaryActorTick.bCanEverTick = true; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); Leaves = CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("Leaves")); Trunks = CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("Trunks")); for (auto* C : { Leaves.Get(), Trunks.Get() }) { C->SetupAttachment(RootComponent); C->SetCullDistances(25000, 60000); } Leaves->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
void APSDTraffic::BeginPlay()
{
	Super::BeginPlay(); Map = GetGameInstance()->GetSubsystem<UPSDMapSubsystem>();
	for (const FKind& K : Kinds) Meshes.Add(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Traffic/SM_Traffic_%s.SM_Traffic_%s"), K.Name, K.Name)));
	Leaves->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Foliage/SM_TreeLeaves.SM_TreeLeaves"))); Trunks->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Foliage/SM_TreeTrunk.SM_TreeTrunk")));
	FRandomStream R(9); TArray<FTransform> Trunk, Crown;
	for (const FVector4f& P : Map->Trees)
	{
		const FRotator Yaw(0, R.FRandRange(0, 360), 0); const float W = P.W * R.FRandRange(1.35f, 1.85f), H = P.Z;   // H: height of a tall tree in cm, 0 for an ordinary one
		if (H <= 0) { const FTransform X(Yaw, FVector(P.X, P.Y, 0), FVector(W)); Trunk.Add(X); Crown.Add(X); continue; }
		Trunk.Add(FTransform(Yaw, FVector(P.X, P.Y, 0), FVector(P.W * 1.9f, P.W * 1.9f, (H - 150) / 320))); const int32 N = FMath::RoundToInt((H - 500) / 220);
		for (int32 K = 0; K < N; ++K) { const float U = float(K) / FMath::Max(1, N - 1), S = P.W * (1.5f + .75f * FMath::Sin(PI * (.22f + U * .7f))); Crown.Add(FTransform(FRotator(0, R.FRandRange(0, 360), 0), FVector(P.X, P.Y, 500 + U * (H - 660) - 550), FVector(S, S, 1.55f))); }
	}
	Leaves->AddInstances(Crown, false); Trunks->AddInstances(Trunk, false);
}
void APSDTraffic::SetActive(bool On) { bActive = On; for (FAgent& A : Agents) if (A.Actor.IsValid()) A.Actor->Destroy(); Agents.Reset(); if (On) if (const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0)) for (int32 I = 0; I < MaxVehicles; ++I) Spawn(P->GetActorLocation(), true); }
FVector APSDTraffic::Lane(const FAgent& A, float S, FVector& Dir) const { const FPSDEdge& E = Map->Edges[A.Edge]; const FVector P = E.At(A.Dir > 0 ? S : E.Length - S, Dir); if (A.Dir < 0) Dir = -Dir; const float O = E.bOneWay ? (E.HalfWidth > 340 ? (A.Lane < .5f ? .5f : -.42f) * E.HalfWidth : 0.f) : E.HalfWidth * .42f; return P + FVector(Dir.Y, -Dir.X, 0) * O; }   // left-hand traffic
bool APSDTraffic::Next(FAgent& A) const
{
	const FPSDEdge& E = Map->Edges[A.Edge]; const int32 N = A.Dir > 0 ? E.B : E.A; float Sum = 0; TArray<TTuple<int32, int32, float>> Opt;
	for (int32 I : Map->Incident[N]) if (I != A.Edge) { const FPSDEdge& Q = Map->Edges[I]; const int32 D = Q.A == N ? 1 : -1; const float W = Pull(Q) * (Q.Name == E.Name ? 2.5f : 1.f); if (W > 0 && !(Q.bOneWay && D < 0)) { Opt.Emplace(I, D, W); Sum += W; } }
	float R = FMath::FRand() * Sum; for (const auto& O : Opt) if ((R -= O.Get<2>()) <= 0) { A.S -= E.Length; A.Edge = O.Get<0>(); A.Dir = O.Get<1>(); return true; } return false;
}
bool APSDTraffic::Spawn(const FVector& Around, bool bFirst)
{
	for (int32 Try = 0; Try < 14; ++Try)
	{
		FAgent A; A.Edge = FMath::RandHelper(Map->Edges.Num()); const FPSDEdge& E = Map->Edges[A.Edge]; if (E.Length < 900 || FMath::FRand() > Pull(E) / 8.f) continue; A.Dir = E.bOneWay || FMath::RandBool() ? 1 : -1; A.S = FMath::FRandRange(0.f, E.Length); A.Lane = FMath::FRand(); FVector D; A.P = Lane(A, A.S, D); const float Q = FVector::Dist2D(A.P, Around); if (Q > 26000 || Q < (bFirst ? 2800 : 14000)) continue;
		float R = FMath::FRand() * 100; for (int32 K = 0; K < UE_ARRAY_COUNT(Kinds); ++K) if ((R -= Kinds[K].Weight) < 0) { A.Kind = K; break; } if (!Meshes[A.Kind]) return false; bool Clear = true; for (const FAgent& B : Agents) Clear &= FVector::Dist2D(A.P, B.P) > Kinds[A.Kind].HalfLen + Kinds[B.Kind].HalfLen + 200; if (!Clear) continue;
		A.VMax = Kinds[A.Kind].Speed * FMath::FRandRange(.8f, 1.15f); A.Yaw = D.Rotation().Yaw; AStaticMeshActor* M = GetWorld()->SpawnActor<AStaticMeshActor>(A.P, FRotator(0, A.Yaw, 0)); M->SetMobility(EComponentMobility::Movable); M->GetStaticMeshComponent()->SetStaticMesh(Meshes[A.Kind]); M->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("BlockAllDynamic")); A.Actor = M; Agents.Add(A); return true;
	}
	return false;
}
bool APSDTraffic::RedAhead(const FAgent& A, float& Stop) const { const FPSDEdge& E = Map->Edges[A.Edge]; const int32 N = A.Dir > 0 ? E.B : E.A; if (!Map->SignalNodes.Contains(N)) return false; const float T = FMath::Fmod(GetWorld()->GetTimeSeconds() + N * 7.f, 36.f), Yaw = FMath::DegreesToRadians(A.Yaw), Local = FMath::Abs(FMath::Cos(Yaw)) > .7f ? T : FMath::Fmod(T + 18.f, 36.f); Stop = E.Length - A.S - 1100.f - Kinds[A.Kind].HalfLen; return Local > 14.f && Stop > -200.f && Stop < 2500.f; }
void APSDTraffic::Tick(float Dt)
{
	Super::Tick(Dt); if (!bActive) return; const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0); if (!P) return; const FVector Me = P->GetActorLocation(); if (Agents.Num() < MaxVehicles) Spawn(Me, false);
	for (int32 I = Agents.Num() - 1; I >= 0; --I)
	{
		FAgent& A = Agents[I]; const FVector F = FRotator(0, A.Yaw, 0).Vector(), R(-F.Y, F.X, 0); float Gap = 1e5f, Stop; auto See = [&](const FVector& Q, float Half) { const FVector D = Q - A.P; const float X = FVector::DotProduct(D, F), Y = FMath::Abs(FVector::DotProduct(D, R)); if (X > 0 && X < 2600 && Y < 170 + X * .02f && !(A.Wait > 6 && Y > 90)) Gap = FMath::Min(Gap, X - Half - Kinds[A.Kind].HalfLen - 130); };
		for (int32 J = 0; J < Agents.Num(); ++J) if (J != I) See(Agents[J].P, Kinds[Agents[J].Kind].HalfLen); 
		// pull out round a stopped player when nothing is coming the other way
		const FVector Pd = Me - A.P; const float Px = FVector::DotProduct(Pd, F), Py = FVector::DotProduct(Pd, R); bool bPass = P->GetVelocity().Size() < 100 && Px > -500 && Px < 1500 && FMath::Abs(Py + A.Shift) < 320;
		if (bPass) for (const FAgent& B : Agents) if (FMath::Cos(FMath::DegreesToRadians(B.Yaw - A.Yaw)) < -.3f) { const float X = FVector::DotProduct(B.P - A.P, F); if (X > -300 && X < 3200 && FMath::Abs(FVector::DotProduct(B.P - A.P, R)) < 450) bPass = false; }
		A.Shift = FMath::FInterpConstantTo(A.Shift, bPass ? 300.f : 0.f, Dt, 160.f); if (A.Shift < 200) See(Me, bPass ? 450 : 200); if (RedAhead(A, Stop)) Gap = FMath::Min(Gap, Stop);
		// one approach at a time through each junction, so crossing vehicles cannot interlock
		{ const FPSDEdge& E = Map->Edges[A.Edge]; const int32 N = A.Dir > 0 ? E.B : E.A; const float Left = E.Length - A.S, Line = E.HalfWidth + 250 + Kinds[A.Kind].HalfLen; if (Map->Incident[N].Num() > 2 && A.Lock != N && Left < Line + 800) { bool bFree = Gap > Left - Line; for (const FAgent& B : Agents) if (B.Lock == N && B.LockEdge != A.Edge) bFree = false; if (bFree || Left < Line - 200) { A.Lock = N; A.LockEdge = A.Edge; } else Gap = FMath::Min(Gap, Left - Line); } if (A.Lock != INDEX_NONE && A.Lock != N && A.S > 600 + Kinds[A.Kind].HalfLen) A.Lock = INDEX_NONE; }
		const float Want = FMath::Min(A.VMax, FMath::Max(0.f, Gap * .75f)); A.V = FMath::Max(0.f, A.V + FMath::Clamp(Want - A.V, -700 * Dt, 170 * Dt)); A.Wait = A.V < 30 ? A.Wait + Dt : 0; A.S += A.V * Dt; bool Dead = FVector::Dist2D(A.P, Me) > 30000 || (A.Wait > 25 && FVector::Dist2D(A.P, Me) > 6000); if (A.S >= Map->Edges[A.Edge].Length) Dead |= !Next(A);
		if (Dead) { if (A.Actor.IsValid()) A.Actor->Destroy(); Agents.RemoveAtSwap(I); continue; }
		FVector D; FVector Goal = Lane(A, FMath::Min(A.S + 220 + A.V * .45f, Map->Edges[A.Edge].Length), D); Goal += FVector(-D.Y, D.X, 0) * A.Shift; A.Yaw = FMath::FixedTurn(A.Yaw, (Goal - A.P).Rotation().Yaw, A.V * .45f * Dt); A.P += FRotator(0, A.Yaw, 0).Vector() * A.V * Dt; FVector Q; FVector C = Lane(A, A.S, Q); C += FVector(-Q.Y, Q.X, 0) * A.Shift; if (FVector::Dist2D(C, A.P) > 600) A.P = FMath::VInterpTo(A.P, C, Dt, 1.f); if (A.Actor.IsValid()) A.Actor->SetActorLocationAndRotation(A.P, FRotator(0, A.Yaw, 0));
	}
}

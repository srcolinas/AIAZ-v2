import type { Resources, DevelopmentCard } from "../types/game";
import { RESOURCE_INFO } from "../types/game";

interface PlayerHandProps {
  resources: Resources;
  cards: DevelopmentCard[];
  playerColor: string;
}

export function PlayerHand({ resources, cards, playerColor }: PlayerHandProps) {
  const resourceEntries = Object.entries(resources) as [
    keyof Resources,
    number
  ][];

  const unplayedCards = cards.filter((c) => !c.played);

  return (
    <div className="bg-white rounded-lg shadow-lg p-4">
      <div className="flex items-center gap-2 mb-4">
        <div
          className="w-4 h-4 rounded-full"
          style={{ backgroundColor: playerColor }}
        />
        <h3 className="text-lg font-semibold text-sierra-800">Your Hand</h3>
      </div>

      {/* Resources */}
      <div className="mb-4">
        <h4 className="text-sm font-medium text-sierra-600 mb-2">Resources</h4>
        <div className="grid grid-cols-5 gap-2">
          {resourceEntries.map(([type, count]) => {
            const info = RESOURCE_INFO[type];
            return (
              <div
                key={type}
                className="flex flex-col items-center p-2 bg-sierra-50 rounded-lg"
                title={info.name}
              >
                <span className="text-2xl">{info.icon}</span>
                <span className="text-lg font-semibold text-sierra-700">
                  {count}
                </span>
              </div>
            );
          })}
        </div>
        <div className="text-right mt-1 text-sm text-sierra-500">
          Total: {Object.values(resources).reduce((a, b) => a + b, 0)} cards
        </div>
      </div>

      {/* Development Cards */}
      {unplayedCards.length > 0 && (
        <div>
          <h4 className="text-sm font-medium text-sierra-600 mb-2">
            Wisdom Cards ({unplayedCards.length})
          </h4>
          <div className="flex flex-wrap gap-2">
            {unplayedCards.map((card, idx) => (
              <CardDisplay key={idx} card={card} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function CardDisplay({ card }: { card: DevelopmentCard }) {
  const cardInfo: Record<string, { name: string; icon: string; desc: string }> =
    {
      guerrero_naoma: {
        name: "Guerrero Naoma",
        icon: "⚔️",
        desc: "Move the Conquistador",
      },
      abundancia_de_la_tierra: {
        name: "Abundancia",
        icon: "🌾",
        desc: "Take 2 resources",
      },
      sabiduria_del_mama: {
        name: "Sabiduría",
        icon: "🔮",
        desc: "Monopoly",
      },
      nuevos_caminos: {
        name: "Nuevos Caminos",
        icon: "🛤️",
        desc: "Build 2 roads",
      },
      avance_ancestral: {
        name: "Avance",
        icon: "🏆",
        desc: "1 Victory Point",
      },
    };

  const info = cardInfo[card.type] || {
    name: card.type,
    icon: "📜",
    desc: "",
  };

  return (
    <div
      className="w-16 h-20 bg-gradient-to-b from-gold-100 to-gold-200 rounded-lg shadow border border-gold-300 flex flex-col items-center justify-center p-1 cursor-pointer hover:shadow-md transition-shadow"
      title={`${info.name}: ${info.desc}`}
    >
      <span className="text-2xl">{info.icon}</span>
      <span className="text-xs text-center text-sierra-700 leading-tight">
        {info.name.split(" ")[0]}
      </span>
    </div>
  );
}

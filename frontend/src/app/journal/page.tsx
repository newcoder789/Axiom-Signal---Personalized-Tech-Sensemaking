import { getJournals } from '@/lib/actions';
import { JournalList } from '../components/journal/JournalList';
import type { JournalListItem } from '../components/journal/JournalCard';

export default async function JournalsPage() {
    const journals: JournalListItem[] = await getJournals();

    return <JournalList journals={journals} />;
}

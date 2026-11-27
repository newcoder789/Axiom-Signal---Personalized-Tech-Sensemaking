import { redirect } from 'next/navigation';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth';
import { getJournals } from '@/lib/actions';
import { JournalList } from '../components/journal/JournalList';
import type { JournalListItem } from '../components/journal/JournalCard';

export default async function JournalsPage() {
    const session = await getServerSession(authOptions);
    if (!session?.user?.id) {
        redirect('/api/auth/signin');
    }

    const journals: JournalListItem[] = await getJournals();

    return <JournalList journals={journals} />;
}
